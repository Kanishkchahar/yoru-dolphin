// Run by test_dolphin.py in a disposable checkout.
#include "projects.h"
#include <QCoreApplication>
#include <QDebug>

int main(int argc, char** argv)
{
    QCoreApplication app(argc, argv);
    const auto badges = Yoru::scan(QDir::currentPath(), {"web", "scripts", "infra", "containers", "plain"},
                                   {"new file", "changed[1]", "clean", "staged", "ignored"});
    const QHash<QString, QStringList> expected{
        {"web", {"yoru-node"}}, {"scripts", {"yoru-python"}}, {"infra", {"yoru-terraform"}},
        {"containers", {"yoru-docker"}}, {"new file", {"yoru-untracked"}},
        {"changed[1]", {"yoru-modified"}}, {"staged", {"yoru-staged"}}
    };
    if (badges.icons != expected || badges.gitDirectory != QDir::cleanPath(QDir::currentPath() + "/../.git")) {
        qCritical() << badges.icons << badges.gitDirectory;
        return 1;
    }
    const auto info = Yoru::summary(QDir::currentPath());
    if (!info.scanned || info.branch.isEmpty() || info.root + "/.git" != badges.gitDirectory
        || info.staged != 1 || info.modified != 1 || info.untracked < 2 || info.conflicts
        || !info.tracking || info.ahead != 1 || info.behind != 0) {
        qCritical() << info.root << info.branch << info.staged << info.modified << info.untracked
                    << info.tracking << info.ahead << info.behind;
        return 2;
    }
    QStringList projects;
    for (const auto& path : Yoru::discoverProjects({QDir::currentPath()}))
        projects << QFileInfo(path).fileName();
    if (projects != QStringList{"containers", "infra", "scripts", "web"}) {
        qCritical() << projects;
        return 3;
    }
    return 0;
}
