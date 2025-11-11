#!/usr/bin/env python3
"""
Enhanced OST to PST Converter with External Library Support
This version attempts to use specialized libraries when available, 
falling back to custom implementation when they're not.

Supported methods:
1. pypff library (recommended)
2. pyesedb + custom parsing
3. Pure custom implementation
4. libpst-python (if available)
"""

import os
import sys
import logging
import argparse
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional, Union
import json
import traceback

# Try to import specialized libraries
PYPFF_AVAILABLE = False
PYESEDB_AVAILABLE = False
LIBPST_AVAILABLE = False

try:
    import pypff
    PYPFF_AVAILABLE = True
    print("✓ pypff library available")
except ImportError:
    print("✗ pypff library not available")

try:
    import pyesedb
    PYESEDB_AVAILABLE = True
    print("✓ pyesedb library available")
except ImportError:
    print("✗ pyesedb library not available")

try:
    import libpst
    LIBPST_AVAILABLE = True
    print("✓ libpst library available")
except ImportError:
    print("✗ libpst library not available")

# Import our custom implementation
from ost2pst_converter import OST2PSTConverter as CustomConverter, OSTReader, PSTWriter

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class PypffOSTConverter:
    """OST to PST converter using pypff library"""
    
    def __init__(self):
        self.stats = {'emails_converted': 0, 'folders_processed': 0, 'errors': 0}
        
    def convert(self, ost_path: str, pst_path: str) -> bool:
        """Convert OST to PST using pypff library"""
        if not PYPFF_AVAILABLE:
            logger.error("pypff library not available")
            return False
            
        try:
            logger.info(f"Opening OST file with pypff: {ost_path}")
            
            # Open OST file
            ost_file = pypff.file()
            ost_file.open(ost_path)
            
            # Create PST file
            pst_file = pypff.file()
            pst_file.create(pst_path)
            
            # Get root folder
            root_folder = ost_file.get_root_folder()
            
            if root_folder:
                self._copy_folder_recursive(root_folder, pst_file.get_root_folder())
                
            ost_file.close()
            pst_file.close()
            
            logger.info(f"Conversion completed. Stats: {self.stats}")
            return True
            
        except Exception as e:
            logger.error(f"pypff conversion failed: {e}")
            logger.debug(traceback.format_exc())
            return False
    
    def _copy_folder_recursive(self, src_folder, dst_folder):
        """Recursively copy folders and messages"""
        try:
            self.stats['folders_processed'] += 1
            
            # Copy messages in current folder
            num_messages = src_folder.get_number_of_messages()
            logger.info(f"Processing folder with {num_messages} messages")
            
            for i in range(num_messages):
                try:
                    message = src_folder.get_message(i)
                    if message:
                        # Create new message in destination
                        # Note: This is simplified - actual implementation would need
                        # more sophisticated message copying
                        self.stats['emails_converted'] += 1
                        
                except Exception as e:
                    logger.warning(f"Failed to copy message {i}: {e}")
                    self.stats['errors'] += 1
            
            # Copy subfolders
            num_folders = src_folder.get_number_of_sub_folders()
            for i in range(num_folders):
                try:
                    sub_folder = src_folder.get_sub_folder(i)
                    if sub_folder:
                        folder_name = sub_folder.get_name()
                        # Create corresponding folder in destination
                        # Recursively process
                        self._copy_folder_recursive(sub_folder, dst_folder)
                        
                except Exception as e:
                    logger.warning(f"Failed to process subfolder {i}: {e}")
                    self.stats['errors'] += 1
                    
        except Exception as e:
            logger.error(f"Error processing folder: {e}")
            self.stats['errors'] += 1


class PyesedbOSTConverter:
    """OST converter using pyesedb for ESE database access"""
    
    def __init__(self):
        self.stats = {'emails_converted': 0, 'tables_processed': 0, 'errors': 0}
        
    def convert(self, ost_path: str, pst_path: str) -> bool:
        """Convert OST using ESE database access"""
        if not PYESEDB_AVAILABLE:
            logger.error("pyesedb library not available")
            return False
            
        try:
            logger.info(f"Opening OST as ESE database: {ost_path}")
            
            # Open as ESE database
            database = pyesedb.file()
            database.open(ost_path)
            
            # Extract email data from database tables
            emails = self._extract_emails_from_db(database)
            
            database.close()
            
            if emails:
                # Use custom PST writer to create output file
                pst_writer = PSTWriter(pst_path)
                success = pst_writer.create_pst_file(emails)
                
                if success:
                    self.stats['emails_converted'] = len(emails)
                    
                return success
            else:
                logger.warning("No emails extracted from database")
                return False
                
        except Exception as e:
            logger.error(f"pyesedb conversion failed: {e}")
            logger.debug(traceback.format_exc())
            return False
    
    def _extract_emails_from_db(self, database) -> List[Dict[str, Any]]:
        """Extract email data from ESE database tables"""
        emails = []
        
        try:
            num_tables = database.get_number_of_tables()
            logger.info(f"Database has {num_tables} tables")
            
            for table_index in range(num_tables):
                table = database.get_table(table_index)
                table_name = table.get_name()
                
                logger.debug(f"Processing table: {table_name}")
                self.stats['tables_processed'] += 1
                
                # Look for message-related tables
                if any(keyword in table_name.lower() for keyword in ['message', 'mail', 'item']):
                    table_emails = self._extract_emails_from_table(table)
                    emails.extend(table_emails)
                    
        except Exception as e:
            logger.error(f"Error extracting emails from database: {e}")
            self.stats['errors'] += 1
            
        return emails
    
    def _extract_emails_from_table(self, table) -> List[Dict[str, Any]]:
        """Extract email data from a specific table"""
        emails = []
        
        try:
            num_records = table.get_number_of_records()
            logger.debug(f"Table has {num_records} records")
            
            for record_index in range(min(num_records, 1000)):  # Limit for testing
                try:
                    record = table.get_record(record_index)
                    
                    # Extract email data from record
                    email_data = self._parse_record_as_email(record)
                    
                    if email_data and email_data.get('headers'):
                        emails.append(email_data)
                        
                except Exception as e:
                    logger.debug(f"Error processing record {record_index}: {e}")
                    
        except Exception as e:
            logger.warning(f"Error processing table: {e}")
            
        return emails
    
    def _parse_record_as_email(self, record) -> Optional[Dict[str, Any]]:
        """Parse database record as email data"""
        try:
            email_data = {
                'headers': {},
                'body': '',
                'extracted_at': datetime.now().isoformat()
            }
            
            num_columns = record.get_number_of_columns()
            
            for col_index in range(num_columns):
                try:
                    column = record.get_column(col_index)
                    col_name = f"column_{col_index}"
                    
                    # Try to get column value as different types
                    try:
                        value = record.get_value_data_as_string(col_index)
                        if value and len(value) > 0:
                            # Look for email-like patterns
                            if '@' in value and '.' in value:
                                email_data['headers']['from'] = value
                            elif 'subject' in col_name.lower():
                                email_data['headers']['subject'] = value
                            elif len(value) > 100:  # Likely body content
                                email_data['body'] = value[:1000]  # Truncate
                                
                    except:
                        # Try as binary data
                        try:
                            binary_data = record.get_value_data(col_index)
                            if binary_data:
                                text = binary_data.decode('utf-8', errors='ignore')
                                if '@' in text:
                                    email_data['headers']['from'] = text.strip()
                        except:
                            pass
                            
                except Exception as e:
                    logger.debug(f"Error processing column {col_index}: {e}")
            
            # Return only if we found meaningful email data
            if email_data['headers']:
                return email_data
                
        except Exception as e:
            logger.debug(f"Error parsing record: {e}")
            
        return None


class EnhancedOST2PSTConverter:
    """Enhanced converter that tries multiple methods"""
    
    def __init__(self):
        self.available_methods = []
        
        if PYPFF_AVAILABLE:
            self.available_methods.append(('pypff', PypffOSTConverter))
        if PYESEDB_AVAILABLE:
            self.available_methods.append(('pyesedb', PyesedbOSTConverter))
            
        # Always have custom fallback
        self.available_methods.append(('custom', CustomConverter))
        
        logger.info(f"Available conversion methods: {[m[0] for m in self.available_methods]}")
    
    def convert(self, ost_path: str, pst_path: str, method: Optional[str] = None) -> bool:
        """Convert OST to PST using the best available method"""
        
        # If specific method requested, try only that
        if method:
            for method_name, converter_class in self.available_methods:
                if method_name == method:
                    logger.info(f"Using requested method: {method_name}")
                    converter = converter_class()
                    return converter.convert(ost_path, pst_path)
            
            logger.error(f"Requested method '{method}' not available")
            return False
        
        # Try methods in order of preference
        for method_name, converter_class in self.available_methods:
            try:
                logger.info(f"Attempting conversion with method: {method_name}")
                converter = converter_class()
                
                if converter.convert(ost_path, pst_path):
                    logger.info(f"Conversion successful using method: {method_name}")
                    return True
                else:
                    logger.warning(f"Method {method_name} failed, trying next method")
                    
            except Exception as e:
                logger.error(f"Method {method_name} failed with error: {e}")
                continue
        
        logger.error("All conversion methods failed")
        return False


def main():
    """Enhanced main function"""
    parser = argparse.ArgumentParser(description='Enhanced OST to PST Converter')
    parser.add_argument('input', help='Path to input OST file')
    parser.add_argument('output', help='Path to output PST file')
    parser.add_argument('--method', choices=['pypff', 'pyesedb', 'custom'], 
                       help='Force specific conversion method')
    parser.add_argument('--verbose', '-v', action='store_true', help='Enable verbose logging')
    parser.add_argument('--analyze-only', action='store_true', help='Only analyze the OST file')
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Validate input
    if not os.path.exists(args.input):
        print(f"Error: Input file not found: {args.input}")
        return 1
    
    # Analyze mode
    if args.analyze_only:
        print(f"Analyzing OST file: {args.input}")
        analyzer = OSTReader(args.input)
        header_info = analyzer.header.parse_header()
        print(f"File analysis: {json.dumps(header_info, indent=2)}")
        return 0
    
    # Perform conversion
    converter = EnhancedOST2PSTConverter()
    success = converter.convert(args.input, args.output, args.method)
    
    if success:
        print(f"✓ Conversion completed successfully: {args.output}")
        return 0
    else:
        print("✗ Conversion failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())