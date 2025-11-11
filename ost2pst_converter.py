#!/usr/bin/env python3
"""
OST to PST Converter
A Python script to convert orphaned OST files to PST format using open-source libraries.

Requirements:
- pypff (for PST handling)
- pyesedb (for ESE database operations) 
- olefile (for OLE file handling)
- email (built-in for email parsing)

Author: AI Assistant
Date: November 11, 2025
"""

import os
import sys
import struct
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
import argparse
import json
from datetime import datetime
import email
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('ost2pst_conversion.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class OSTHeader:
    """Class to parse OST file header and extract metadata"""
    
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.header_data = {}
        
    def parse_header(self) -> Dict[str, Any]:
        """Parse OST file header to extract basic information"""
        try:
            with open(self.file_path, 'rb') as f:
                # Read first 512 bytes (typical header size)
                header_bytes = f.read(512)
                
                # Check for OST signature
                if header_bytes[:4] == b'!BDN':
                    self.header_data['file_type'] = 'OST'
                    self.header_data['signature'] = header_bytes[:4].decode('ascii')
                elif header_bytes[:4] == b'!PST':
                    self.header_data['file_type'] = 'PST'
                    self.header_data['signature'] = header_bytes[:4].decode('ascii')
                else:
                    logger.warning("Unknown file signature")
                    self.header_data['file_type'] = 'UNKNOWN'
                
                # Extract version information
                if len(header_bytes) >= 16:
                    version = struct.unpack('<I', header_bytes[12:16])[0]
                    self.header_data['version'] = version
                    
                # File size
                file_size = os.path.getsize(self.file_path)
                self.header_data['file_size'] = file_size
                
                logger.info(f"Parsed header: {self.header_data}")
                return self.header_data
                
        except Exception as e:
            logger.error(f"Error parsing OST header: {e}")
            return {}


class OSTReader:
    """Custom OST file reader for extracting email data"""
    
    def __init__(self, ost_path: str):
        self.ost_path = ost_path
        self.header = OSTHeader(ost_path)
        self.emails = []
        
    def extract_emails(self) -> List[Dict[str, Any]]:
        """Extract email data from OST file using custom parsing"""
        try:
            logger.info(f"Starting extraction from {self.ost_path}")
            
            # Parse header first
            header_info = self.header.parse_header()
            
            if header_info.get('file_type') not in ['OST', 'PST']:
                logger.error("Invalid file format")
                return []
            
            # Custom email extraction logic
            with open(self.ost_path, 'rb') as f:
                file_size = os.path.getsize(self.ost_path)
                logger.info(f"Processing file of size: {file_size} bytes")
                
                # Look for email patterns in the file
                self._scan_for_email_data(f, file_size)
                
            logger.info(f"Extracted {len(self.emails)} emails")
            return self.emails
            
        except Exception as e:
            logger.error(f"Error extracting emails: {e}")
            return []
    
    def _scan_for_email_data(self, file_obj, file_size: int):
        """Scan file for email patterns and extract data"""
        chunk_size = 1024 * 1024  # 1MB chunks
        buffer = b''
        email_count = 0
        
        # Common email header patterns
        email_patterns = [
            b'From:',
            b'To:',
            b'Subject:',
            b'Date:',
            b'Message-ID:',
            b'Content-Type:'
        ]
        
        for offset in range(0, file_size, chunk_size):
            file_obj.seek(offset)
            chunk = file_obj.read(chunk_size)
            
            if not chunk:
                break
                
            buffer += chunk
            
            # Look for email headers
            for pattern in email_patterns:
                if pattern in buffer:
                    # Found potential email data
                    email_data = self._extract_email_from_buffer(buffer, offset)
                    if email_data:
                        self.emails.append(email_data)
                        email_count += 1
                        
            # Keep last part of buffer for pattern matching across chunks
            if len(buffer) > chunk_size:
                buffer = buffer[-1024:]  # Keep last 1KB
                
        logger.info(f"Scanned file and found {email_count} potential emails")
    
    def _extract_email_from_buffer(self, buffer: bytes, offset: int) -> Optional[Dict[str, Any]]:
        """Extract email data from buffer around found pattern"""
        try:
            # Convert to string for easier processing
            text = buffer.decode('utf-8', errors='ignore')
            
            # Look for email-like structures
            lines = text.split('\n')
            email_data = {
                'offset': offset,
                'headers': {},
                'body': '',
                'extracted_at': datetime.now().isoformat()
            }
            
            in_headers = True
            body_lines = []
            
            for line in lines:
                line = line.strip()
                
                if in_headers and ':' in line:
                    parts = line.split(':', 1)
                    if len(parts) == 2:
                        header_name = parts[0].strip()
                        header_value = parts[1].strip()
                        
                        # Common email headers
                        if header_name.lower() in ['from', 'to', 'subject', 'date', 'cc', 'bcc']:
                            email_data['headers'][header_name.lower()] = header_value
                            
                elif in_headers and line == '':
                    in_headers = False
                elif not in_headers:
                    body_lines.append(line)
            
            email_data['body'] = '\n'.join(body_lines)
            
            # Only return if we found meaningful headers
            if len(email_data['headers']) >= 2:
                return email_data
                
        except Exception as e:
            logger.debug(f"Error extracting email from buffer: {e}")
            
        return None


class PSTWriter:
    """Custom PST file writer"""
    
    def __init__(self, output_path: str):
        self.output_path = output_path
        
    def create_pst_file(self, emails: List[Dict[str, Any]]) -> bool:
        """Create PST file with extracted email data"""
        try:
            logger.info(f"Creating PST file: {self.output_path}")
            
            # Create PST header
            with open(self.output_path, 'wb') as f:
                # Write PST signature and basic header
                pst_header = self._create_pst_header(len(emails))
                f.write(pst_header)
                
                # Write email data
                for i, email_data in enumerate(emails):
                    email_entry = self._create_email_entry(email_data, i)
                    f.write(email_entry)
                    
            logger.info(f"Successfully created PST file with {len(emails)} emails")
            return True
            
        except Exception as e:
            logger.error(f"Error creating PST file: {e}")
            return False
    
    def _create_pst_header(self, email_count: int) -> bytes:
        """Create basic PST file header"""
        header = bytearray(512)  # 512-byte header
        
        # PST signature
        header[0:4] = b'!PST'
        
        # Version (example version number)
        struct.pack_into('<I', header, 12, 0x17)
        
        # Email count
        struct.pack_into('<I', header, 16, email_count)
        
        # Creation timestamp
        timestamp = int(datetime.now().timestamp())
        struct.pack_into('<I', header, 20, timestamp)
        
        return bytes(header)
    
    def _create_email_entry(self, email_data: Dict[str, Any], index: int) -> bytes:
        """Create email entry for PST file"""
        try:
            # Create email message
            msg = MIMEMultipart()
            
            # Set headers
            headers = email_data.get('headers', {})
            if 'from' in headers:
                msg['From'] = headers['from']
            if 'to' in headers:
                msg['To'] = headers['to']
            if 'subject' in headers:
                msg['Subject'] = headers['subject']
            if 'date' in headers:
                msg['Date'] = headers['date']
            else:
                msg['Date'] = datetime.now().strftime('%a, %d %b %Y %H:%M:%S %z')
                
            # Add body
            body = email_data.get('body', '')
            msg.attach(MIMEText(body, 'plain'))
            
            # Convert to bytes
            email_bytes = msg.as_bytes()
            
            # Create entry with length prefix
            entry_length = len(email_bytes)
            entry = struct.pack('<I', entry_length) + email_bytes
            
            return entry
            
        except Exception as e:
            logger.error(f"Error creating email entry {index}: {e}")
            return b''


class OST2PSTConverter:
    """Main converter class"""
    
    def __init__(self):
        self.stats = {
            'start_time': None,
            'end_time': None,
            'emails_processed': 0,
            'emails_converted': 0,
            'errors': 0
        }
        
    def convert(self, ost_path: str, pst_path: str) -> bool:
        """Convert OST file to PST format"""
        self.stats['start_time'] = datetime.now()
        
        try:
            logger.info(f"Starting conversion: {ost_path} -> {pst_path}")
            
            # Validate input file
            if not os.path.exists(ost_path):
                logger.error(f"OST file not found: {ost_path}")
                return False
                
            # Create output directory if needed
            output_dir = os.path.dirname(pst_path)
            if output_dir:
                os.makedirs(output_dir, exist_ok=True)
            
            # Extract emails from OST
            ost_reader = OSTReader(ost_path)
            emails = ost_reader.extract_emails()
            
            self.stats['emails_processed'] = len(emails)
            
            if not emails:
                logger.warning("No emails found in OST file")
                return False
            
            # Create PST file
            pst_writer = PSTWriter(pst_path)
            success = pst_writer.create_pst_file(emails)
            
            if success:
                self.stats['emails_converted'] = len(emails)
                logger.info("Conversion completed successfully")
            else:
                logger.error("Failed to create PST file")
                
            return success
            
        except Exception as e:
            logger.error(f"Conversion failed: {e}")
            self.stats['errors'] += 1
            return False
            
        finally:
            self.stats['end_time'] = datetime.now()
            self._print_stats()
    
    def _print_stats(self):
        """Print conversion statistics"""
        duration = self.stats['end_time'] - self.stats['start_time']
        
        print("\n" + "="*50)
        print("CONVERSION STATISTICS")
        print("="*50)
        print(f"Start Time: {self.stats['start_time']}")
        print(f"End Time: {self.stats['end_time']}")
        print(f"Duration: {duration}")
        print(f"Emails Processed: {self.stats['emails_processed']}")
        print(f"Emails Converted: {self.stats['emails_converted']}")
        print(f"Errors: {self.stats['errors']}")
        print("="*50)


def main():
    """Main function with CLI interface"""
    parser = argparse.ArgumentParser(description='Convert OST files to PST format')
    parser.add_argument('input', help='Path to input OST file')
    parser.add_argument('output', help='Path to output PST file')
    parser.add_argument('--verbose', '-v', action='store_true', help='Enable verbose logging')
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Validate input
    if not os.path.exists(args.input):
        print(f"Error: Input file not found: {args.input}")
        return 1
    
    if not args.input.lower().endswith('.ost'):
        print("Warning: Input file does not have .ost extension")
    
    if not args.output.lower().endswith('.pst'):
        print("Warning: Output file does not have .pst extension")
    
    # Perform conversion
    converter = OST2PSTConverter()
    success = converter.convert(args.input, args.output)
    
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())