#pragma once
#include <QDir>
#include <QDirIterator>
#include <QHash>
#include <QSet>
#include <QStringList>
#ifdef YORU_GIT
#include <git2.h>
#endif

namespace Yoru {
struct Badges {
    QHash<QString, QStringList> icons;
    QString gitDirectory;
};

#ifdef YORU_PROJECTS
inline QString project(const QDir& dir)
{
    if (dir.exists("package.json"))
        return "yoru-node";
    if (dir.exists("pyproject.toml") || dir.exists("requirements.txt") || dir.exists("setup.py"))
        return "yoru-python";
    if (dir.exists("Dockerfile") || dir.exists("compose.yaml") || dir.exists("docker-compose.yml")
        || dir.exists("compose.yml") || dir.exists("docker-compose.yaml"))
        return "yoru-docker";
    QDirIterator tf(dir.path(), {"*.tf", "*.tf.json"}, QDir::Files | QDir::NoSymLinks);
    return tf.hasNext() ? "yoru-terraform" : QString();
}
#endif

#ifdef YORU_GIT
inline QString statusIcon(unsigned status)
{
    if (status & GIT_STATUS_CONFLICTED)
        return "yoru-conflict";
    if (status & (GIT_STATUS_WT_MODIFIED | GIT_STATUS_WT_RENAMED | GIT_STATUS_WT_TYPECHANGE | GIT_STATUS_WT_DELETED))
        return "yoru-modified";
    if (status & GIT_STATUS_WT_NEW)
        return "yoru-untracked";
    if (status & (GIT_STATUS_INDEX_NEW | GIT_STATUS_INDEX_MODIFIED | GIT_STATUS_INDEX_RENAMED | GIT_STATUS_INDEX_TYPECHANGE))
        return "yoru-staged";
    return {};
}

// Never spawn a shell, execute Git hooks, or update the index while browsing.
inline void gitBadges(const QDir& dir, const QSet<QString>& files, Badges& result)
{
    if (files.isEmpty() || git_libgit2_init() < 0)
        return;
    git_repository* repo = nullptr;
    if (git_repository_open_ext(&repo, QFile::encodeName(dir.path()).constData(), 0, nullptr) == 0
        && git_repository_workdir(repo) && !git_repository_is_bare(repo)) {
        result.gitDirectory = QDir::cleanPath(QFile::decodeName(git_repository_path(repo)));
        const QDir root(QFile::decodeName(git_repository_workdir(repo)));
        const auto relative = root.relativeFilePath(dir.absolutePath());
        const QString prefix = relative == "." ? QString() : relative + "/";
        QList<QByteArray> names;
        for (const auto& name : files)
            names << QFile::encodeName(prefix + name);
        QList<char*> paths;
        for (auto& name : names)
            paths << name.data();
        git_status_options options;
        git_status_options_init(&options, GIT_STATUS_OPTIONS_VERSION);
        options.flags = GIT_STATUS_OPT_INCLUDE_UNTRACKED | GIT_STATUS_OPT_DISABLE_PATHSPEC_MATCH
            | GIT_STATUS_OPT_EXCLUDE_SUBMODULES | GIT_STATUS_OPT_NO_REFRESH;
        options.pathspec = {paths.data(), size_t(paths.size())};
        git_status_foreach_ext(repo, &options, [](const char* path, unsigned state, void* data) {
            const auto icon = statusIcon(state);
            if (!icon.isEmpty())
                static_cast<Badges*>(data)->icons[QFileInfo(QFile::decodeName(path)).fileName()] << icon;
            return 0;
        }, &result);
    }
    git_repository_free(repo);
    git_libgit2_shutdown();
}
#endif

inline Badges scan(const QString& parent, const QSet<QString>& folders, const QSet<QString>& files)
{
    Badges result;
    const QDir dir(parent);
#ifdef YORU_PROJECTS
    for (const auto& name : folders) {
        const auto badge = project(QDir(dir.filePath(name)));
        if (!badge.isEmpty())
            result.icons[name] << badge;
    }
#endif
#ifdef YORU_GIT
    gitBadges(dir, files, result);
#endif
    return result;
}
}
