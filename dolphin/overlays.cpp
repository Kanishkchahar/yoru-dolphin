// Folder badges are view decorations. No per-directory files are needed.
#include <KCoreDirLister>
#include <KFileItem>
#include <KOverlayIconPlugin>
#include <QCoreApplication>
#include <QIcon>
#include <QUrl>

class YoruOverlays final : public KOverlayIconPlugin {
    Q_OBJECT
    Q_PLUGIN_METADATA(IID "org.kde.overlayicon.yoru")

public:
    QStringList getOverlays(const QUrl& url) override
    {
        if (!url.isLocalFile() || QCoreApplication::applicationName() != "dolphin"
            || QIcon::themeName() != "Yoru-Dolphin")
            return {};

        const auto name = url.fileName();
        QString badge;
        if (name == "src")
            badge = "yoru-source";
        else if (name == ".git")
            badge = "yoru-branch";
        else if (name == "build")
            badge = "yoru-build";
        else if (name == "node_modules")
            badge = "yoru-modules";
        else
            return {};

        // This runs on the UI thread. Only use metadata Dolphin already has.
        const auto item = KCoreDirLister::cachedItemForUrl(url);
        if (item.isNull() || !item.isDir() || item.isLink())
            return {};
        return {badge};
    }
};

#include "overlays.moc"
