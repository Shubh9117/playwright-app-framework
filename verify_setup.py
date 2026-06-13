"""Verification script to check if the Event Creation framework is properly set up.

Run this script to verify all dependencies are installed and configuration is correct.

Usage:
    python verify_setup.py
"""

import sys
from pathlib import Path


def check_python_version():
    """Check Python version is 3.8+."""
    print("📦 Checking Python version...")
    if sys.version_info < (3, 8):
        print(f"  ✗ Python 3.8+ required, you have {sys.version_info.major}.{sys.version_info.minor}")
        return False
    print(f"  ✓ Python {sys.version_info.major}.{sys.version_info.minor} detected")
    return True


def check_dependencies():
    """Check if required packages are installed."""
    print("\n📚 Checking dependencies...")
    dependencies = [
        ("playwright", "Playwright"),
        ("pytest", "Pytest"),
        ("openpyxl", "openpyxl"),
    ]
    
    all_installed = True
    for package_name, display_name in dependencies:
        try:
            __import__(package_name)
            print(f"  ✓ {display_name} installed")
        except ImportError:
            print(f"  ✗ {display_name} NOT installed")
            all_installed = False
    
    return all_installed


def check_project_structure():
    """Check if required project files exist."""
    print("\n📁 Checking project structure...")
    required_files = [
        "browser_setup.py",
        "tests/conftest.py",
        "tests/test_event_creation.py",
        "tests/pages/event_page.py",
        "tests/pages/app_flow.py",
        "tests/pages/login_page.py",
        "tests/support/excel_handler.py",
        "README.md",
        "EVENT_CREATION_GUIDE.md",
    ]
    
    all_exist = True
    project_root = Path(__file__).parent
    
    for file_path in required_files:
        full_path = project_root / file_path
        if full_path.exists():
            print(f"  ✓ {file_path}")
        else:
            print(f"  ✗ {file_path} NOT found")
            all_exist = False
    
    return all_exist


def check_directories():
    """Check if required directories exist."""
    print("\n📂 Checking required directories...")
    required_dirs = [
        "tests/pages",
        "tests/support",
        "test_data",
    ]
    
    all_exist = True
    project_root = Path(__file__).parent
    
    for dir_path in required_dirs:
        full_path = project_root / dir_path
        if full_path.exists() and full_path.is_dir():
            print(f"  ✓ {dir_path}/")
        else:
            print(f"  ✗ {dir_path}/ NOT found or not a directory")
            all_exist = False
    
    return all_exist


def check_excel_file():
    """Check if test data Excel file exists."""
    print("\n📊 Checking Excel test data...")
    excel_path = Path(__file__).parent / "test_data" / "EventTestCases.xlsx"
    
    if excel_path.exists():
        print(f"  ✓ {excel_path.relative_to(Path(__file__).parent)}")
        return True
    else:
        print(f"  ✗ {excel_path.relative_to(Path(__file__).parent)} NOT found")
        print(f"    Run: python tests/create_test_excel.py")
        return False


def check_config():
    """Check if test configuration looks good."""
    print("\n⚙️  Checking test configuration...")
    test_file = Path(__file__).parent / "tests" / "test_event_creation.py"
    
    try:
        with open(test_file, "r") as f:
            content = f.read()
            
            if "TEST_USERNAME" in content and "TEST_PASSWORD" in content:
                print("  ✓ Test credentials configured")
                
                # Check if default values are set
                if 'TEST_USERNAME = "faculty@socs.su.in"' in content:
                    print("  ⚠ Using default test credentials")
                    print("    Consider setting environment variables:")
                    print("    $env:TEST_USERNAME = 'your_username'")
                    print("    $env:TEST_PASSWORD = 'your_password'")
                
                return True
            else:
                print("  ✗ Test credentials not configured")
                return False
    except Exception as e:
        print(f"  ✗ Could not read test configuration: {e}")
        return False


def check_playwright_browsers():
    """Check if Playwright browsers are installed."""
    print("\n🌐 Checking Playwright browsers...")
    try:
        from playwright.sync_api import sync_playwright
        
        with sync_playwright() as p:
            try:
                browser = p.chromium.launch()
                browser.close()
                print("  ✓ Chromium browser installed and working")
                return True
            except Exception as e:
                print(f"  ✗ Chromium browser error: {e}")
                print("    Run: playwright install chromium")
                return False
    except Exception as e:
        print(f"  ✗ Could not check Playwright: {e}")
        return False


def print_summary(results):
    """Print verification summary."""
    print("\n" + "=" * 60)
    print("VERIFICATION SUMMARY")
    print("=" * 60)
    
    total = len(results)
    passed = sum(1 for r in results if r)
    failed = total - passed
    
    if failed == 0:
        print(f"✓ All checks passed! ({passed}/{total})")
        print("\n✅ Your Event Creation framework is ready!")
        print("\nNext steps:")
        print("1. Create Excel test data (if not already done):")
        print("   python tests/create_test_excel.py")
        print("\n2. Update test credentials in tests/test_event_creation.py")
        print("\n3. Customize test data in test_data/EventTestCases.xlsx")
        print("\n4. Run the tests:")
        print("   pytest tests/test_event_creation.py -v -s")
        print("\nFor more information, see:")
        print("- README.md - Project overview")
        print("- EVENT_CREATION_GUIDE.md - Detailed guide")
        return 0
    else:
        print(f"✗ {failed} check(s) failed, {passed} passed ({passed}/{total})")
        print("\n❌ Please fix the issues above before running tests.")
        print("\nCommon fixes:")
        print("1. Install dependencies: pip install -r requirements.txt")
        print("2. Install Playwright browsers: playwright install chromium")
        print("3. Create Excel file: python tests/create_test_excel.py")
        print("4. Check environment variables are set correctly")
        return 1


def main():
    """Run all verification checks."""
    print("🔍 Event Creation Framework Verification")
    print("=" * 60)
    
    results = [
        check_python_version(),
        check_dependencies(),
        check_project_structure(),
        check_directories(),
        check_excel_file(),
        check_config(),
        check_playwright_browsers(),
    ]
    
    return print_summary(results)


if __name__ == "__main__":
    sys.exit(main())
