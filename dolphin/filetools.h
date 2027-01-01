#pragma once

#include <QDir>
#include <QFile>
#include <QImageReader>
#include <QImageWriter>
#include <QPainter>
#include <QProcess>
#include <QRegularExpression>
#include <QUrl>

namespace Yoru {
inline QStringList compareArguments(const QStringList& paths)
{
    if (paths.size() != 2 || paths[0] == paths[1])
        return {};
    for (const auto& path : paths) {
        const QFileInfo file(path);
        if (!file.isAbsolute() || !file.isFile() || file.isSymLink() || !file.isReadable())
            return {};
    }
    return {"--diff", paths[0], paths[1]};
}

inline QString markdownLink(const QString& path)
{
    auto label = QFileInfo(path).fileName();
    label.replace(QRegularExpression("[\\r\\n]+"), " ");
    for (QChar c : QString("\\[]*_`<>~"))
        label.replace(c, QString("\\") + c);
    auto url = QUrl::fromLocalFile(path).toEncoded();
    url.replace("(", "%28").replace(")", "%29");
    return "[" + label + "](" + QString::fromLatin1(url) + ")";
}

inline QUrl githubUrl(const QString& remote)
{
    // Build a new HTTPS URL from two validated names. Never pass remote
    // credentials, a different host, a query string or a fragment to the browser.
    static const QRegularExpression pattern(
        R"(\A(?:https?://(?:[^/@\s]+@)?github\.com/|git@github\.com:|ssh://git@github\.com(?::22)?/)([a-z0-9-]+)/([a-z0-9_.-]+)/?\z)",
        QRegularExpression::CaseInsensitiveOption);
    const auto match = pattern.match(remote.trimmed());
    if (!match.hasMatch())
        return {};
    auto name = match.captured(2);
    if (name.endsWith(".git", Qt::CaseInsensitive))
        name.chop(4);
    if (name.isEmpty() || name == "." || name == "..")
        return {};
    return QUrl("https://github.com/" + match.captured(1) + "/" + name);
}

inline QUrl githubRepository(const QString& directory)
{
    for (const auto& remote : {"origin", "upstream"}) {
        QProcess git;
        git.setWorkingDirectory(directory);
        git.start("git", {"config", "--local", "--no-includes", "--get", QString("remote.") + remote + ".url"});
        if (!git.waitForFinished(3000) || git.exitCode() != 0)
            continue;
        auto url = githubUrl(QString::fromUtf8(git.readAllStandardOutput()));
        if (url.isValid())
            return url;
    }
    return {};
}

struct ExportOptions {
    QByteArray format;
    int maxEdge = 0;
    int quality = -1;
    bool suffix = false;
};

inline QString exportImage(const QString& path, const ExportOptions& options, QString& error)
{
    const QFileInfo source(path);
    if (!source.isFile() || source.isSymLink()) {
        error = "Expected a local image file.";
        return {};
    }
    QImageReader reader(path);
    reader.setAutoTransform(true);
    auto image = reader.read();
    if (image.isNull()) {
        error = reader.errorString();
        return {};
    }
    const int limit = options.maxEdge;
    if (limit > 0 && qMax(image.width(), image.height()) > limit)
        image = image.scaled(limit, limit, Qt::KeepAspectRatio, Qt::SmoothTransformation);
    if (options.format == "jpg" && image.hasAlphaChannel()) {
        QImage opaque(image.size(), QImage::Format_RGB32);
        opaque.fill(Qt::white);
        QPainter(&opaque).drawImage(0, 0, image);
        image = opaque;
    }
    const QString stem = source.completeBaseName() + (options.suffix ? "-export" : "");
    const QString extension = "." + QString::fromLatin1(options.format);
    QFile output;
    // Reserve the output atomically, including when two inputs share a stem.
    for (int n = 1; n <= 999; ++n) {
        const auto tail = n == 1 ? QString() : "-" + QString::number(n);
        output.setFileName(source.dir().filePath(stem + tail + extension));
        if (output.open(QIODevice::WriteOnly | QIODevice::NewOnly))
            break;
        if (!options.suffix || !output.exists())
            break;
    }
    if (!output.isOpen()) {
        error = output.errorString();
        return {};
    }
    QImageWriter writer(&output, options.format);
    if (options.quality >= 0 && options.format != "png")
        writer.setQuality(options.quality);
    if (!writer.write(image) || !output.flush()) {
        error = writer.errorString();
        output.remove();
        return {};
    }
    return output.fileName();
}

inline QString exportImages(const QStringList& paths, const ExportOptions& options)
{
    QStringList failures;
    QString saved;
    int count = 0;
    for (const auto& path : paths) {
        QString error;
        saved = exportImage(path, options, error);
        if (!saved.isEmpty())
            ++count;
        else if (failures.size() < 5)
            failures << QFileInfo(path).fileName() + " — " + error;
    }
    if (paths.size() == 1 && count == 1)
        return "Saved " + saved;
    return QString("Saved %1 of %2 copies beside the originals.").arg(count).arg(paths.size())
        + (failures.isEmpty() ? QString() : "\n\n" + failures.join('\n'));
}
}
