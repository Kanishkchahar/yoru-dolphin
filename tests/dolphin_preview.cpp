#include <QListWidget>
#include <QTemporaryDir>
#include <QTest>
#include "preview.cpp"

// Supply the same accessible list structure as Dolphin without private headers.
class DolphinItemListView : public QListWidget {
    Q_OBJECT
public:
    using QListWidget::QListWidget;
};

class PreviewTest : public QObject {
    Q_OBJECT
private Q_SLOTS:
    void navigate()
    {
        QTemporaryDir sample;
        QVERIFY(sample.isValid());
        QDir folder(sample.path());
        QVERIFY(folder.mkdir("subdir"));
        for (auto name : {"a.txt", "filtered.txt", "z.txt", "b #1.txt"}) {
            QFile file(folder.filePath(name));
            QVERIFY(file.open(QIODevice::WriteOnly));
            file.write(name);
        }
        KCoreDirLister lister;
        QVERIFY(lister.openUrl(QUrl::fromLocalFile(folder.path())));
        QTRY_VERIFY(lister.isFinished());

        QWidget container;
        DolphinItemListView rows(&container);
        rows.addItems({"z.txt", "subdir", "b #1.txt", "a.txt"});
        rows.setCurrentRow(0);
        container.show();
        auto dialog = new PreviewDialog(&container, KFileItem(QUrl::fromLocalFile(folder.filePath("z.txt"))));
        dialog->show();
        QTRY_VERIFY(dialog->isActiveWindow());

        auto step = [dialog](Qt::Key key, const QString& expected) {
            QTest::keyClick(dialog->focusWidget() ? dialog->focusWidget() : dialog, key);
            QCOMPARE(dialog->windowTitle(), expected);
            QTRY_VERIFY(dialog->findChildren<QPlainTextEdit*>().size() == 1);
            auto text = dialog->findChild<QPlainTextEdit*>();
            QVERIFY(text);
            QCOMPARE(text->toPlainText(), expected);
            QVERIFY(dialog->isVisible());
        };
        step(Qt::Key_Left, "z.txt");
        step(Qt::Key_Right, "b #1.txt");
        step(Qt::Key_Right, "a.txt");
        step(Qt::Key_Right, "a.txt");
        // Change the visible rows while the preview stays open.
        rows.item(1)->setText("filtered.txt");
        rows.item(2)->setText("a.txt");
        rows.item(3)->setText("b #1.txt");
        step(Qt::Key_Right, "b #1.txt");
        step(Qt::Key_Left, "a.txt");
        step(Qt::Key_Left, "filtered.txt");
        step(Qt::Key_Left, "z.txt");
        QCOMPARE(rows.currentRow(), 0);
        QTest::keyClick(dialog, Qt::Key_Space);
        QVERIFY(!dialog->isVisible());
    }
};

QTEST_MAIN(PreviewTest)
#include "dolphin_preview.moc"
