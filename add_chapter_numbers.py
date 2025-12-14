#!/usr/bin/env python3
"""
Add chapter numbers to book titles in quran_books_nbt.txt
Ensures all titles remain under Minecraft's 32-character limit

Examples:
  "Al-Fatiha" -> "1. Al-Fatiha"
  "Al-Baqara Vol 1/4" -> "2. Al-Baqara Vol 1/4"
"""

import re
import shutil


def add_chapter_numbers(input_file, dry_run=False, create_backup=True):
    """Add chapter numbers to all book titles"""

    print(f"Reading: {input_file}")
    with open(input_file, 'r', encoding='utf-8') as f:
        content = f.read()

    # Extract all current titles and their chapter numbers from comments
    # Pattern: # N. Surah-Name ... followed by title:"Name" or title:"Name Vol X/Y"

    lines = content.split('\n')
    output_lines = []
    current_chapter = None

    for line in lines:
        # Check if this is a chapter comment header
        chapter_match = re.match(r'^# (\d+)\. ', line)
        if chapter_match:
            current_chapter = chapter_match.group(1)
            output_lines.append(line)
            continue

        # Check if this line contains a book title
        title_match = re.search(r'title:"([^"]+)"', line)
        if title_match and current_chapter:
            old_title = title_match.group(1)

            # Skip if already has chapter number
            if re.match(r'^\d+\. ', old_title):
                output_lines.append(line)
                continue

            # Add chapter number
            new_title = f"{current_chapter}. {old_title}"

            # Verify it's under 32 characters
            if len(new_title) > 32:
                print(f"WARNING: Title too long ({len(new_title)} chars): {new_title}")
                print(f"  Keeping original: {old_title}")
                output_lines.append(line)
                continue

            # Replace in line
            new_line = line.replace(f'title:"{old_title}"', f'title:"{new_title}"')
            output_lines.append(new_line)
        else:
            output_lines.append(line)

    # Count modifications
    old_titles = re.findall(r'title:"([^"]+)"', content)
    new_content = '\n'.join(output_lines)
    new_titles = re.findall(r'title:"([^"]+)"', new_content)

    modified_count = sum(1 for old, new in zip(old_titles, new_titles) if old != new)

    print(f"\nChanges:")
    print(f"  Titles modified: {modified_count}")
    print(f"  Total books: {len(old_titles)}")

    # Show sample changes
    print(f"\nSample changes:")
    samples = 0
    for old, new in zip(old_titles, new_titles):
        if old != new and samples < 5:
            print(f"  {old} -> {new}")
            samples += 1

    # Check for titles over 32 chars
    long_titles = [t for t in new_titles if len(t) > 32]
    if long_titles:
        print(f"\nERROR: {len(long_titles)} titles exceed 32 characters!")
        for title in long_titles[:5]:
            print(f"  [{len(title)} chars] {title}")
        if not dry_run:
            print("\nAborting - titles would exceed limit!")
            return

    # Check longest title
    max_len = max(len(t) for t in new_titles)
    max_title = max(new_titles, key=len)
    print(f"\nLongest title: {max_len} chars (limit: 32)")
    print(f"  \"{max_title}\"")

    if dry_run:
        print("\n[DRY RUN] No files modified")
        return

    # Create backup
    if create_backup:
        backup_path = input_file + '.backup'
        shutil.copy2(input_file, backup_path)
        print(f"\nBackup created: {backup_path}")

    # Write output
    with open(input_file, 'w', encoding='utf-8') as f:
        f.write(new_content)

    print(f"\n[SUCCESS] File updated: {input_file}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description='Add chapter numbers to book titles in quran_books_nbt.txt',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument('--dry-run', action='store_true',
                       help='Preview changes without modifying file')
    parser.add_argument('--no-backup', action='store_true',
                       help='Skip backup creation')
    parser.add_argument('input_file', nargs='?',
                       default='quran_books_nbt.txt',
                       help='Input file (default: quran_books_nbt.txt)')

    args = parser.parse_args()

    add_chapter_numbers(
        input_file=args.input_file,
        dry_run=args.dry_run,
        create_backup=not args.no_backup
    )
