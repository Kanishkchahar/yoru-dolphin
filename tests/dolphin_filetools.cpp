// Invoked by test_dolphin.py in a disposable Git checkout.
#include "filetools.h"
#include <QCoreApplication>
#include <QDebug>
#include <cassert>

int main(int argc, char** argv)
{
    QCoreApplication app(argc, argv);
    const QUrl repo("https://github.com/example/notes");
    for (auto remote : {"https://github.com/example/notes.git", "git@github.com:example/notes",
                        "https://user:token@github.com/example/notes.git", "ssh://git@github.com/example/notes.git/"})
        assert(Yoru::githubUrl(remote) == repo);
    for (auto remote : {"https://github.com.local/example/notes", "https://github.com/example/..",
                        "git@elsewhere:example/notes.git", "https://github.com/example/notes?secret=1"})
        assert(!Yoru::githubUrl(remote).isValid());
    assert(Yoru::githubRepository(QDir::currentPath()) == repo);
    const auto link = Yoru::markdownLink("/tmp/a [b] (1)#.png");
    assert(link.startsWith("[a \\[b\\] (1)#.png](file:///tmp/a%20"));
    assert(link.endsWith("%20%281%29%23.png)"));

    QImage image(240, 120, QImage::Format_ARGB32);
    image.fill(Qt::transparent);
    for (auto path : {"a [b].png", "second.png"})
        assert(image.save(path));
    const QStringList paths{QDir::current().absoluteFilePath("a [b].png"), QDir::current().absoluteFilePath("second.png")};
    assert(Yoru::compareArguments(paths) == (QStringList{"--diff", paths[0], paths[1]}));
    assert(Yoru::compareArguments({paths[1], paths[0]})[1] == paths[1]);
    assert(Yoru::compareArguments({paths[0]}).isEmpty());
    assert(Yoru::compareArguments({paths[0], paths[0]}).isEmpty());
    assert(Yoru::compareArguments({paths[0], paths[1], paths[0]}).isEmpty());
    assert(Yoru::compareArguments({paths[0], QDir::currentPath()}).isEmpty());
    assert(Yoru::compareArguments({paths[0], "second.png"}).isEmpty());
    assert(QFile::link(paths[1], "link.png"));
    assert(Yoru::compareArguments({paths[0], QDir::current().absoluteFilePath("link.png")}).isEmpty());
    const Yoru::ExportOptions png{"png", 80, -1, true};
    assert(Yoru::exportImages(paths, png).startsWith("Saved 2 of 2"));
    assert(Yoru::exportImages(paths, png).startsWith("Saved 2 of 2"));
    for (auto stem : {"a [b]", "second"}) {
        assert(QImage(QString(stem) + ".png").size() == image.size());
        assert(QImage(QString(stem) + "-export.png").size() == QSize(80, 40));
        assert(QImage(QString(stem) + "-export-2.png").size() == QSize(80, 40));
    }
    QString error;
    assert(Yoru::exportImage(paths[0], {"png"}, error).isEmpty());
    assert(!error.isEmpty());
    assert(Yoru::exportImage("missing.png", png, error).isEmpty());
    for (const auto& fmt : {QByteArray("jpg"), QByteArray("webp")}) {
        if (!QImageWriter::supportedImageFormats().contains(fmt))
            continue;
        const auto path = Yoru::exportImage(paths[0], {fmt, 1000, 75, true}, error);
        const QImage result(path);
        assert(result.size() == image.size());
        if (fmt == "jpg")
            assert(result.pixelColor(10, 10) == QColor(Qt::white));
    }
}
