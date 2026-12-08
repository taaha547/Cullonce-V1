from pathlib import Path
import unittest,tempfile,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from service import Studio

class ImportRecovery(unittest.TestCase):
    def test_invalid_folder_preserves_open_project_and_accepts_retry(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);studio=Studio()
            try:
                studio.open(root/'project',True)
                with self.assertRaisesRegex(ValueError,'available photo folder'):
                    studio.add_photos(str(root/'missing'))
                self.assertEqual(studio.project.path,root/'project')
                source=root/'photos';source.mkdir()
                with self.assertRaisesRegex(ValueError,'No supported'):
                    studio.import_photos(source)
                # Inventory only. No synthetic image is used as inference evidence.
                (source/'frame.gif').write_bytes(b'GIF89a')
                studio.import_photos(source)
                studio.import_photos(source)
                self.assertEqual(len(studio.project.rows()),1)
            finally:studio.close()

    def test_locked_project_does_not_close_current_project(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            first, second = Studio(), Studio()
            try:
                first.open(root/'first', True)
                second.open(root/'second', True)
                with self.assertRaisesRegex(ValueError, 'already open'):
                    first.open(root/'second')
                self.assertEqual(first.project.path, root/'first')
                with self.assertRaisesRegex(ValueError, 'already open'):
                    second.open(root/'first')
            finally:
                first.close()
                second.close()

    def test_last_opened_project_survives_restart(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            marker = root/'last.txt'
            app = Studio(marker)
            try:
                app.open(root/'photoshoot', True)
            finally:
                app.close()
            self.assertEqual(Path(Studio(marker).snapshot()['recent_project']), root/'photoshoot')

    def test_cancelled_inventory_can_be_retried(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            app = Studio()
            try:
                app.open(root/'project', True)
                source = root/'photos'
                source.mkdir()
                (source/'inventory.jpg').write_bytes(b'inventory only')
                app.cancelled.set()
                with self.assertRaises(InterruptedError):
                    app.import_photos(source)
                self.assertEqual(app.project.rows(), [])
                app.cancelled.clear()
                app.import_photos(source)
                self.assertEqual(len(app.project.rows()), 1)
            finally:
                app.close()

    def test_full_export_destination_leaves_selection_retryable(self):
        from unittest.mock import patch
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            app = Studio()
            try:
                app.open(root/'project', True)
                source = root/'source'
                source.mkdir()
                (source/'test.jpg').write_bytes(b'export integrity fixture')
                app.import_photos(source)
                rows = app.project.rows()
                rows[0].update(selected=1, decision='keep')
                with app.project.edit() as db:
                    app.project.write_decisions(db, rows)
                with patch('service.shutil.disk_usage', return_value=SimpleNamespace(free=0)):
                    with self.assertRaisesRegex(ValueError, 'enough space'):
                        app.export(root/'delivery')
                self.assertEqual(list((root/'delivery').iterdir()), [])
                self.assertEqual(app.project.rows()[0]['selected'], 1)
                app.export(root/'delivery')
                self.assertEqual(len(list((root/'delivery').glob('*/export-receipt.json'))), 1)
            finally:
                app.close()
