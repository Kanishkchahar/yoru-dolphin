#pragma once
#include "badges.h"

namespace Yoru {
#ifdef YORU_PROJECTS
inline QStringList discoverProjects(const QStringList& roots)
{
    QStringList found;
    for (const auto& root : roots) {
        if (!QDir::isAbsolutePath(root) || QFileInfo(root).isSymLink())
            continue;
        QDirIterator children(root, QDir::Dirs | QDir::NoDotAndDotDot | QDir::NoSymLinks);
        int visited = 0;
        while (children.hasNext() && ++visited <= 500 && found.size() < 40) {
            QDir dir(children.next());
            if (dir.exists(".git") || dir.exists("Cargo.toml") || dir.exists("go.mod")
                || dir.exists("CMakeLists.txt") || !project(dir).isEmpty())
                found << dir.absolutePath();
        }
    }
    found.removeDuplicates();
    found.sort(Qt::CaseInsensitive);
    return found;
}
#endif

#ifdef YORU_GIT
struct Summary {
    QString root, branch;
    int modified = 0, staged = 0, untracked = 0, conflicts = 0;
    size_t ahead = 0, behind = 0;
    bool tracking = false;
    bool scanned = false;
};

inline Summary summary(const QString& path)
{
    Summary info;
    if (path.isEmpty() || git_libgit2_init() < 0)
        return info;
    git_repository* repo = nullptr;
    if (!git_repository_open_ext(&repo, QFile::encodeName(path).constData(), 0, nullptr)
        && git_repository_workdir(repo) && !git_repository_is_bare(repo)) {
        info.root = QDir::cleanPath(QFile::decodeName(git_repository_workdir(repo)));
        git_reference *head = nullptr, *upstream = nullptr;
        if (!git_repository_head(&head, repo)) {
            if (git_repository_head_detached(repo)) {
                char id[9];
                git_oid_tostr(id, sizeof(id), git_reference_target(head));
                info.branch = QString("HEAD %1").arg(id);
            } else {
                info.branch = QString::fromUtf8(git_reference_shorthand(head));
                if (!git_branch_upstream(&upstream, head))
                    info.tracking = !git_graph_ahead_behind(&info.ahead, &info.behind, repo,
                        git_reference_target(head), git_reference_target(upstream));
            }
        } else if (!git_reference_lookup(&head, repo, "HEAD")) {
            info.branch = QString::fromUtf8(git_reference_symbolic_target(head)).section('/', 2);
        }
        git_reference_free(upstream);
        git_reference_free(head);
        git_status_options opts;
        git_status_options_init(&opts, GIT_STATUS_OPTIONS_VERSION);
        opts.flags = GIT_STATUS_OPT_INCLUDE_UNTRACKED | GIT_STATUS_OPT_EXCLUDE_SUBMODULES
            | GIT_STATUS_OPT_NO_REFRESH;
        info.scanned = !git_status_foreach_ext(repo, &opts, [](const char*, unsigned state, void* data) {
            auto& result = *static_cast<Summary*>(data);
            if (state & GIT_STATUS_CONFLICTED) ++result.conflicts;
            if (state & GIT_STATUS_WT_NEW) ++result.untracked;
            if (state & (GIT_STATUS_WT_MODIFIED | GIT_STATUS_WT_DELETED | GIT_STATUS_WT_RENAMED
                         | GIT_STATUS_WT_TYPECHANGE)) ++result.modified;
            if (state & (GIT_STATUS_INDEX_NEW | GIT_STATUS_INDEX_MODIFIED | GIT_STATUS_INDEX_DELETED
                         | GIT_STATUS_INDEX_RENAMED | GIT_STATUS_INDEX_TYPECHANGE)) ++result.staged;
            return 0;
        }, &info);
    }
    git_repository_free(repo);
    git_libgit2_shutdown();
    return info;
}
#endif
}
