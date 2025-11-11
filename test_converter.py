#!/usr/bin/env python3
"""
Test script for OST2PST Converter
Verifies installation and basic functionality
"""

import os
import sys
import tempfile
import struct
from datetime import datetime

def create_test_ost():
    """Create a minimal test OST file"""
    test_data = bytearray(1024)  # 1KB test file
    
    # Add OST signature
    test_data[0:4] = b'!BDN'  # OST signature
    
    # Add some metadata
    struct.pack_into('<I', test_data, 12, 0x17)  # Version
    struct.pack_into('<I', test_data, 16, 1)     # Email count
    
    # Add fake email data
    email_header = b'From: test@example.com\r\nTo: user@example.com\r\nSubject: Test Email\r\n\r\nThis is a test email body.\r\n'
    test_data[512:512+len(email_header)] = email_header
    
    return bytes(test_data)

def test_import():
    """Test if modules can be imported"""
    print("Testing module imports...")
    
    try:
        from ost2pst_converter import OST2PSTConverter, OSTReader, PSTWriter
        print("✓ Basic converter modules imported successfully")
    except ImportError as e:
        print(f"✗ Error importing basic converter: {e}")
        return False
    
    try:
        from enhanced_ost2pst_converter import EnhancedOST2PSTConverter
        print("✓ Enhanced converter imported successfully")
    except ImportError as e:
        print(f"✗ Error importing enhanced converter: {e}")
        return False
    
    return True

def test_libraries():
    """Test availability of optional libraries"""
    print("\nTesting optional libraries...")
    
    libraries = [
        ('pypff', 'PST/OST file handling'),
        ('pyesedb', 'ESE database access'),
        ('olefile', 'OLE file handling'),
        ('tqdm', 'Progress bars'),
        ('click', 'CLI interface')
    ]
    
    available = 0
    for lib_name, description in libraries:
        try:
            __import__(lib_name)
            print(f"✓ {lib_name} - {description}")
            available += 1
        except ImportError:
            print(f"✗ {lib_name} - {description} (not available)")
    
    print(f"\nLibrary availability: {available}/{len(libraries)}")
    return available

def test_basic_conversion():
    """Test basic conversion functionality"""
    print("\nTesting basic conversion...")
    
    try:
        from ost2pst_converter import OST2PSTConverter, OSTReader
        
        # Create test OST file
        with tempfile.NamedTemporaryFile(suffix='.ost', delete=False) as test_ost:
            test_ost.write(create_test_ost())
            test_ost_path = test_ost.name
        
        # Create test PST output path
        with tempfile.NamedTemporaryFile(suffix='.pst', delete=False) as test_pst:
            test_pst_path = test_pst.name
        
        # Test OST reading
        reader = OSTReader(test_ost_path)
        header_info = reader.header.parse_header()
        
        if header_info.get('file_type') == 'OST':
            print("✓ OST file header parsing works")
        else:
            print("✗ OST file header parsing failed")
            return False
        
        # Test conversion
        converter = OST2PSTConverter()
        success = converter.convert(test_ost_path, test_pst_path)
        
        if success and os.path.exists(test_pst_path):
            print("✓ Basic conversion test passed")
            result = True
        else:
            print("✗ Basic conversion test failed")
            result = False
        
        # Cleanup
        try:
            os.unlink(test_ost_path)
            os.unlink(test_pst_path)
        except:
            pass
            
        return result
        
    except Exception as e:
        print(f"✗ Basic conversion test failed with error: {e}")
        return False

def test_enhanced_converter():
    """Test enhanced converter functionality"""
    print("\nTesting enhanced converter...")
    
    try:
        from enhanced_ost2pst_converter import EnhancedOST2PSTConverter
        
        converter = EnhancedOST2PSTConverter()
        
        if converter.available_methods:
            print(f"✓ Enhanced converter initialized with methods: {[m[0] for m in converter.available_methods]}")
            return True
        else:
            print("✗ No conversion methods available in enhanced converter")
            return False
            
    except Exception as e:
        print(f"✗ Enhanced converter test failed: {e}")
        return False

def main():
    """Run all tests"""
    print("OST2PST Converter Test Suite")
    print("=" * 40)
    print(f"Python version: {sys.version}")
    print(f"Test time: {datetime.now()}")
    print("=" * 40)
    
    tests = [
        ("Module Import", test_import),
        ("Library Availability", lambda: test_libraries() > 0),
        ("Basic Conversion", test_basic_conversion),
        ("Enhanced Converter", test_enhanced_converter)
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        print(f"\n{test_name}:")
        print("-" * len(test_name))
        
        try:
            results[test_name] = test_func()
        except Exception as e:
            print(f"✗ Test failed with exception: {e}")
            results[test_name] = False
    
    # Summary
    print("\n" + "=" * 40)
    print("TEST SUMMARY")
    print("=" * 40)
    
    passed = sum(1 for result in results.values() if result)
    total = len(results)
    
    for test_name, result in results.items():
        status = "PASS" if result else "FAIL"
        print(f"{test_name}: {status}")
    
    print(f"\nOverall: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! The converter is ready to use.")
        return 0
    elif passed > 0:
        print("⚠️ Some tests failed, but basic functionality should work.")
        return 1
    else:
        print("❌ All tests failed. Check installation and dependencies.")
        return 2

if __name__ == "__main__":
    sys.exit(main())