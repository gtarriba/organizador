import tempfile
import unittest
from pathlib import Path

import organizar as org


def crear(carpeta: Path, *nombres: str) -> None:
    for n in nombres:
        (carpeta / n).write_text(f"contenido de {n}")


def contenido(carpeta: Path) -> set[str]:
    """Todas las rutas de archivo (relativas), sin el registro."""
    return {str(p.relative_to(carpeta)) for p in carpeta.rglob("*")
            if p.is_file() and p.name != org.LOG_NOMBRE}


class TestOrganizador(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_categorias(self):
        self.assertEqual(org.categoria_de(Path("a.JPG")), "Imágenes")
        self.assertEqual(org.categoria_de(Path("a.pdf")), "Documentos")
        self.assertEqual(org.categoria_de(Path("a.mp3")), "Audio")
        self.assertEqual(org.categoria_de(Path("a.mkv")), "Video")
        self.assertEqual(org.categoria_de(Path("a.tar.gz")), "Comprimidos")
        self.assertEqual(org.categoria_de(Path("app.AppImage")), "Instaladores")
        self.assertEqual(org.categoria_de(Path("raro.xyz")), "Otros")
        self.assertEqual(org.categoria_de(Path("sin_extension")), "Otros")

    def test_simulacion_no_mueve_nada(self):
        crear(self.dir, "foto.png", "doc.pdf")
        antes = contenido(self.dir)
        movs = org.organizar(self.dir, aplicar=False)
        self.assertEqual(len(movs), 2)
        self.assertEqual(contenido(self.dir), antes)
        self.assertFalse((self.dir / org.LOG_NOMBRE).exists())

    def test_aplicar_clasifica(self):
        crear(self.dir, "foto.png", "doc.pdf", "cancion.mp3", "raro.xyz")
        org.organizar(self.dir, aplicar=True)
        self.assertEqual(contenido(self.dir), {
            "Imágenes/foto.png", "Documentos/doc.pdf",
            "Audio/cancion.mp3", "Otros/raro.xyz",
        })

    def test_ignora_ocultos_descargas_en_curso_y_subcarpetas(self):
        crear(self.dir, ".oculto", "pelicula.mkv.part", "bajando.crdownload")
        (self.dir / "MiCarpeta").mkdir()
        crear(self.dir / "MiCarpeta", "dentro.pdf")
        movs = org.organizar(self.dir, aplicar=True)
        self.assertEqual(movs, [])
        self.assertTrue((self.dir / "MiCarpeta" / "dentro.pdf").exists())

    def test_no_sobrescribe_si_hay_conflicto(self):
        (self.dir / "Imágenes").mkdir()
        crear(self.dir / "Imágenes", "foto.png")
        crear(self.dir, "foto.png")
        org.organizar(self.dir, aplicar=True)
        self.assertEqual(contenido(self.dir), {"Imágenes/foto.png", "Imágenes/foto (1).png"})
        self.assertEqual((self.dir / "Imágenes" / "foto.png").read_text(), "contenido de foto.png")

    def test_deshacer_restaura_todo(self):
        crear(self.dir, "foto.png", "doc.pdf", "cancion.mp3")
        antes = contenido(self.dir)
        org.organizar(self.dir, aplicar=True)
        restaurados = org.deshacer(self.dir)
        self.assertEqual(len(restaurados), 3)
        self.assertEqual(contenido(self.dir), antes)
        # Las carpetas creadas por el organizador desaparecen y el registro también.
        self.assertFalse((self.dir / "Imágenes").exists())
        self.assertFalse((self.dir / org.LOG_NOMBRE).exists())

    def test_deshacer_no_borra_carpetas_que_ya_existian(self):
        (self.dir / "Documentos").mkdir()
        crear(self.dir, "doc.pdf")
        org.organizar(self.dir, aplicar=True)
        org.deshacer(self.dir)
        self.assertTrue((self.dir / "Documentos").is_dir())

    def test_deshacer_solo_la_ultima_ejecucion(self):
        crear(self.dir, "a.pdf")
        org.organizar(self.dir, aplicar=True)
        crear(self.dir, "b.png")
        org.organizar(self.dir, aplicar=True)
        org.deshacer(self.dir)
        self.assertEqual(contenido(self.dir), {"Documentos/a.pdf", "b.png"})
        org.deshacer(self.dir)
        self.assertEqual(contenido(self.dir), {"a.pdf", "b.png"})

    def test_deshacer_sin_registro(self):
        self.assertEqual(org.deshacer(self.dir), [])


if __name__ == "__main__":
    unittest.main()
