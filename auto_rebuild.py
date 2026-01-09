"""
Автоматическая пересборка exe файла после изменений
"""
import subprocess
import sys
import os
from pathlib import Path

def rebuild_exe():
    """Автоматическая пересборка exe файла"""
    print("=" * 50)
    print("Автоматическая пересборка exe файла")
    print("=" * 50)
    print()
    
    # Удаление старых файлов сборки
    build_dir = Path("build")
    dist_dir = Path("dist")
    spec_files = list(Path(".").glob("*.spec"))
    
    if build_dir.exists():
        print("Удаление старой папки build...")
        import shutil
        shutil.rmtree(build_dir, ignore_errors=True)
    
    if dist_dir.exists():
        print("Удаление старой папки dist...")
        import shutil
        shutil.rmtree(dist_dir, ignore_errors=True)
    
    for spec_file in spec_files:
        if spec_file.name != "BoostyBookUploader.spec":  # Сохраняем основной spec
            print(f"Удаление {spec_file.name}...")
            spec_file.unlink(missing_ok=True)
    
    print()
    print("Начало сборки...")
    print()
    
    # Запуск сборки через build_fixed.bat
    build_script = Path("build_fixed.bat")
    if build_script.exists():
        try:
            # Запуск batch файла
            result = subprocess.run(
                [str(build_script)],
                cwd=Path.cwd(),
                shell=True,
                capture_output=False
            )
            
            if result.returncode == 0:
                print()
                print("=" * 50)
                print("Пересборка завершена успешно!")
                print("=" * 50)
                print()
                print("Новый exe файл: dist\\BoostyBookUploader.exe")
                return True
            else:
                print()
                print("=" * 50)
                print("ОШИБКА ПРИ СБОРКЕ!")
                print("=" * 50)
                return False
        except Exception as e:
            print(f"Ошибка при запуске сборки: {e}")
            return False
    else:
        print("Ошибка: build_fixed.bat не найден!")
        return False

if __name__ == "__main__":
    success = rebuild_exe()
    input("\nНажмите Enter для выхода...")
    sys.exit(0 if success else 1)

