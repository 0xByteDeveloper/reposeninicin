# Project.py — TEK PROJE giriş noktası (kullanıcı talebi: "Project.exe veya
# Project.py'ye bastığımda her şey çalışsın").
#
# Kullanım:
#   python3 Project.py unpack <paketli-dosya>            → dosya → teşhis → aç (TÜM aşamalar)
#   python3 Project.py unpack <dosya> --stage idata      → OKV + .idata/TLS/çerez yeniden-inşası → FULLUNPACK_v3
#   python3 Project.py unpack <dosya> --referans <özgün> → devirt + FULLUNPACK v2 geri-yazımı
#   python3 Project.py matris                            → sürüm matrisi (bilinen örnekler)
#   python3 Project.py izleme                            → kampanya durumu + λ=3,0 protokolü
#   python3 Project.py test                              → tüm test paketi (unittest)
#
# Sıfır dış bağımlılık (K11): yalnız Python 3 stdlib.
import os
import sys
import unittest

KOK = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KOK)


def _test_kos():
    """Tüm test paketini keşfet ve koş (134+ test · K7)."""
    yukleyici = unittest.TestLoader()
    suite = yukleyici.discover(os.path.join(KOK, 'tests'), pattern='test_*.py')
    calistirici = unittest.TextTestRunner(verbosity=1)
    sonuc = calistirici.run(suite)
    return 0 if sonuc.wasSuccessful() else 1


def main():
    argv = sys.argv[1:]
    if argv and argv[0] == 'test':
        return _test_kos()
    from vmp394.cli import ana
    return ana(argv)


if __name__ == '__main__':
    sys.exit(main())
