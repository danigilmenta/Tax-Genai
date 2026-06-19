import subprocess
import sys
import os

def main():
    print("=====================================================")
    print("AI Tax Advisor - Comprehensive Test Suite")
    print("=====================================================")
    
    # Locate backend path
    base_dir = os.path.dirname(os.path.abspath(__file__))
    backend_dir = os.path.join(base_dir, "backend")
    
    test_files = [
        ("Tax Calculator (Math Verification)", "app/tests/test_calculator.py"),
        ("PDF Parser (Regex Patterns)", "app/tests/test_pdf_parser.py"),
        ("RAG Pipeline (Indexing & Search)", "app/tests/test_rag.py"),
        ("Agent Routing & State", "app/tests/test_agents.py"),
        ("API Integration (Auth, Profile, Chat)", "app/tests/test_api.py"),
    ]
    
    total_passed = 0
    total_failed = 0
    
    for name, test_file in test_files:
        print(f"\n--- [{name}] ---")
        cmd = [sys.executable, "-m", "unittest", test_file, "-v"]
        res = subprocess.run(cmd, cwd=backend_dir)
        
        if res.returncode == 0:
            total_passed += 1
            print(f"  [PASS] {name}: PASSED")
        else:
            total_failed += 1
            print(f"  [FAIL] {name}: FAILED")
    
    print("\n=====================================================")
    print(f"Results: {total_passed} suites passed, {total_failed} suites failed")
    print("=====================================================")
    
    if total_failed > 0:
        sys.exit(1)

if __name__ == "__main__":
    main()
