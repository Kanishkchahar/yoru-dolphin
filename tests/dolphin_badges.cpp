// Run by test_dolphin.py in a disposable checkout.
#include "badges.h"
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
    return 0;
}
