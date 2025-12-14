import json
import os
import urllib.request
import re
import socket

# Set timeout for downloads
socket.setdefaulttimeout(30)

# Configuration
BASE_URL = "https://raw.githubusercontent.com/semarketir/quranjson/master/source"
OUTPUT_DIR = "quran_data"
OUTPUT_FILE = "quran_books_nbt.txt"

# Minecraft book constraints
MAX_LINE_PIXELS = 114          # Hard limit: book GUI line width
MAX_LINES_PER_PAGE = 12        # Conservative (Minecraft allows 14)
MAX_PAGE_JSON_LENGTH = 1024    # Hard limit: JSON chars per page

# Character width mapping for Minecraft's default font
CHAR_WIDTHS = {
    # Narrow characters (2-5px)
    'i': 2, 'I': 4, 'l': 3, 't': 4, 'f': 5,
    '!': 2, '.': 2, ',': 2, ':': 2, ';': 2, '|': 2,
    "'": 3, '"': 5, '(': 4, ')': 4, ' ': 4,

    # Conservative default for unmapped chars
    'default': 6
}

# Populate common characters (6px each)
for char in 'abcdeghmnopqrsuvwxyz':
    CHAR_WIDTHS[char] = 6
for char in 'ABCDEFGHJKLMNOPQRSTUVWXYZ':
    CHAR_WIDTHS[char] = 6
for char in '0123456789':
    CHAR_WIDTHS[char] = 6
CHAR_WIDTHS['k'] = 5
CHAR_WIDTHS['-'] = 6
CHAR_WIDTHS['?'] = 6

# Tracking for spot-check report
verses_for_review = []
overflow_words = {}  # Track unique overflow words: {word: pixels}
split_verses = {}  # Track ALL verses that are split, format: {(chapter, verse): [chunk_lines]}

def download_file(url, filepath):
    """Download a file from URL to filepath"""
    os.makedirs(os.path.dirname(filepath), exist_ok=True)

    # Skip if already downloaded
    if os.path.exists(filepath):
        print(f"[OK] Already exists: {os.path.basename(filepath)}")
        return True

    try:
        print(f"Downloading: {os.path.basename(filepath)}...", end=" ", flush=True)
        urllib.request.urlretrieve(url, filepath)
        print("[OK]")
        return True
    except Exception as e:
        print(f"[ERROR] {e}")
        return False

def escape_minecraft_text(text):
    """Escape special characters for Minecraft JSON text in .mcfunction files"""
    # For .mcfunction files, we need single escaping:
    # - actual newline → \\n in file
    # - quote → \\"
    text = text.replace('\\', '\\\\')  # Escape any existing backslashes first
    text = text.replace('"', '\\"')    # Escape quotes
    text = text.replace('\n', '\\n')   # Convert newlines to \\n for the file
    return text

def calculate_pixel_width(text):
    """Calculate pixel width using Minecraft's font"""
    total_pixels = 0
    for char in text:
        total_pixels += CHAR_WIDTHS.get(char, CHAR_WIDTHS['default'])
    return total_pixels

def predict_line_breaks(text, max_pixels=MAX_LINE_PIXELS):
    """
    Predict where Minecraft will wrap text to new lines.
    Returns list of lines, or None if overflow detected.
    """
    words = text.split()
    lines = []
    current_line = ''

    for word in words:
        test_line = current_line + ' ' + word if current_line else word
        test_pixels = calculate_pixel_width(test_line)

        if test_pixels <= max_pixels:
            current_line = test_line
        else:
            if current_line:
                lines.append(current_line)
            current_line = word

            # Flag single words that exceed line width
            if calculate_pixel_width(word) > max_pixels:
                overflow_words[word] = calculate_pixel_width(word)

    if current_line:
        lines.append(current_line)

    return lines

def count_rendered_lines(text):
    """Count how many lines text will occupy in Minecraft"""
    lines = predict_line_breaks(text)
    return len(lines) if lines else None

def split_long_verse(verse_num, verse_text, max_lines_per_chunk=8):
    """
    Split verse into chunks respecting pixel width and line limits.

    Args:
        verse_num: Verse number (e.g., "282")
        verse_text: Verse content without number
        max_lines_per_chunk: Max lines per chunk (8 leaves room for other verses)

    Returns:
        List of verse chunk strings with prefixes
    """
    first_prefix = f"{verse_num}. "
    continuation_prefix = f"{verse_num}. (continued) "

    words = verse_text.split()
    chunks = []
    current_chunk_words = []
    is_first_chunk = True

    for word in words:
        # Test adding this word
        test_words = current_chunk_words + [word]
        test_text = ' '.join(test_words)

        # Add appropriate prefix
        prefix = first_prefix if is_first_chunk else continuation_prefix
        full_test = prefix + test_text

        # Count lines
        line_count = count_rendered_lines(full_test)

        # Check if exceeds limit
        if line_count and line_count > max_lines_per_chunk and current_chunk_words:
            # Save current chunk
            chunk_text = ' '.join(current_chunk_words)
            chunks.append(prefix + chunk_text)

            # Start new chunk
            current_chunk_words = [word]
            is_first_chunk = False
        else:
            current_chunk_words.append(word)

    # Add final chunk
    if current_chunk_words:
        chunk_text = ' '.join(current_chunk_words)
        prefix = first_prefix if is_first_chunk else continuation_prefix
        chunks.append(prefix + chunk_text)

    return chunks

def create_title_page(chapter_name, chapter_num, verse_count, place, volume_info=None):
    """Create a formatted title page for a book or volume"""
    # Build title text with actual newlines
    if volume_info:
        # Multi-volume title page
        title_text = f"Surah {chapter_name}\n\nChapter {chapter_num}\n{verse_count} Verses\n\n───────────\n{volume_info}\nRevealed in {place}\n\nTranslation: Talal Itani\n(Clear Quran)"
    else:
        # Single volume title page
        title_text = f"Surah {chapter_name}\n\nChapter {chapter_num}\n{verse_count} Verses\n\n───────────\nRevealed in {place}\n\nTranslation: Talal Itani\n(Clear Quran)"

    title_escaped = escape_minecraft_text(title_text)
    return f'{{"text":"{title_escaped}","color":"dark_green"}}'

def split_into_pages(verses, chapter_name, chapter_num, verse_count, place):
    """Split verses into pages respecting line limits"""
    pages = []

    # Title page (unchanged)
    title_page = create_title_page(chapter_name, chapter_num, verse_count, place)
    pages.append(title_page)

    current_page_elements = []  # Verse strings for current page
    current_page_lines = 0

    for verse_num, verse_text in verses.items():
        num = verse_num.replace("verse_", "")
        full_verse = f"{num}. {verse_text}"

        # Count lines for this verse
        verse_lines = count_rendered_lines(full_verse)

        if verse_lines is None or verse_lines > 12:
            # Verse too long - split it
            verse_chunks = split_long_verse(num, verse_text, max_lines_per_chunk=12)

            # Track this split verse
            key = (chapter_num, num)
            if key not in split_verses:
                split_verses[key] = []

            for chunk in verse_chunks:
                chunk_lines = count_rendered_lines(chunk)

                # Track every chunk's line count
                split_verses[key].append(chunk_lines)

                separator_lines = 2 if current_page_elements else 0
                total_lines = current_page_lines + separator_lines + chunk_lines

                if total_lines > MAX_LINES_PER_PAGE and current_page_elements:
                    # Save page, start new one
                    page_text = '\n\n'.join(current_page_elements)
                    escaped = escape_minecraft_text(page_text)
                    pages.append(f'{{"text":"{escaped}"}}')

                    current_page_elements = [chunk]
                    current_page_lines = chunk_lines
                else:
                    current_page_elements.append(chunk)
                    current_page_lines = total_lines

                # Track chunks with high line counts (keep this for flagging close to limit)
                if chunk_lines >= 12:
                    verses_for_review.append({
                        'chapter': chapter_num,
                        'verse': num,
                        'lines': chunk_lines,
                        'reason': 'high_chunk_lines'
                    })
        else:
            # Normal verse
            separator_lines = 2 if current_page_elements else 0
            total_lines = current_page_lines + separator_lines + verse_lines

            if total_lines > MAX_LINES_PER_PAGE and current_page_elements:
                # Save page, start new one
                page_text = '\n\n'.join(current_page_elements)
                escaped = escape_minecraft_text(page_text)
                pages.append(f'{{"text":"{escaped}"}}')

                current_page_elements = [full_verse]
                current_page_lines = verse_lines
            else:
                current_page_elements.append(full_verse)
                current_page_lines = total_lines

            # Track high line counts
            if verse_lines >= 10:
                verses_for_review.append({
                    'chapter': chapter_num,
                    'verse': num,
                    'lines': verse_lines,
                    'reason': 'high_line_count'
                })

    # Add final page
    if current_page_elements:
        page_text = '\n\n'.join(current_page_elements)
        escaped = escape_minecraft_text(page_text)
        pages.append(f'{{"text":"{escaped}"}}')

    return pages

def find_verse_boundary(pages, split_idx):
    """
    Find a safe split point that doesn't break a verse.
    If split_idx lands on a continuation, back up to verse start.

    Returns: Adjusted split index that respects verse boundaries
    """
    if split_idx >= len(pages):
        return split_idx

    # Check if we're landing on a continuation
    page_text = pages[split_idx]

    # Extract text content from JSON page
    # Format: {"text":"...verse content..."}
    if '"text":"' in page_text:
        text_start = page_text.find('"text":"') + 8
        text_end = page_text.find('"', text_start + 1)
        if text_end == -1:
            text_end = page_text.find('"}', text_start)

        if text_start > 7 and text_end > text_start:
            content = page_text[text_start:text_end]

            # Check if this page is a continuation
            if ". (continued)" in content:
                # Extract verse number from continuation
                # Format: "264. (continued) text..."
                verse_num_end = content.find(". (continued)")
                if verse_num_end > 0:
                    verse_num = content[:verse_num_end].strip()

                    # Scan backwards to find where this verse started
                    for i in range(split_idx - 1, -1, -1):
                        prev_page = pages[i]
                        if '"text":"' in prev_page:
                            prev_start = prev_page.find('"text":"') + 8
                            prev_end = prev_page.find('"', prev_start + 1)
                            if prev_end == -1:
                                prev_end = prev_page.find('"}', prev_start)

                            if prev_start > 7 and prev_end > prev_start:
                                prev_content = prev_page[prev_start:prev_end]

                                # Check if this is the start of the verse
                                # Format: "264. Some text..." (without "continued")
                                if prev_content.startswith(f"{verse_num}. ") and "(continued)" not in prev_content:
                                    # Found the start - split before this verse
                                    return i

    # No continuation found, split here is safe
    return split_idx

def generate_book_nbt(chapter_name, chapter_num, pages, slot_num, verse_count, place):
    """Generate book NBT data only (no command wrapper) - splits into volumes if > 100 pages"""
    MAX_PAGES_PER_BOOK = 100

    # Clean chapter name for title
    clean_name = chapter_name.replace("'", "")

    books = []

    # Check if we need to split into volumes
    if len(pages) <= MAX_PAGES_PER_BOOK:
        # Single volume
        pages_str = ",".join(pages)
        book_nbt = f'written_book[written_book_content={{title:"{clean_name}",author:"The Quran - Modern English Translation by Talal Itani",pages:[{pages_str}]}}]'
        books.append({
            'nbt': book_nbt,
            'slot': slot_num,
            'pages': len(pages),
            'volume': None,
            'title': clean_name
        })
    else:
        # Split into multiple volumes with verse-aware boundaries
        # Skip the original title page (first page) - we'll create new ones per volume
        content_pages = pages[1:]  # Remove original title page

        total_volumes = (len(content_pages) - 1) // MAX_PAGES_PER_BOOK + 1

        current_start = 0
        vol_num = 0

        while current_start < len(content_pages):
            vol_num += 1

            # Calculate intended end for this volume
            intended_end = min(current_start + MAX_PAGES_PER_BOOK, len(content_pages))

            # Adjust end to respect verse boundaries
            actual_end = find_verse_boundary(content_pages, intended_end)

            # Get pages for this volume (without title page)
            volume_content_pages = content_pages[current_start:actual_end]

            # Create volume-specific title page
            volume_info = f"Volume {vol_num} of {total_volumes}"
            volume_title_page = create_title_page(chapter_name, chapter_num, verse_count, place, volume_info)

            # Combine title page with content pages
            volume_pages = [volume_title_page] + volume_content_pages

            pages_str = ",".join(volume_pages)
            volume_title = f"{clean_name} Vol {vol_num}/{total_volumes}"

            book_nbt = f'written_book[written_book_content={{title:"{volume_title}",author:"The Quran - Modern English Translation by Talal Itani",pages:[{pages_str}]}}]'
            books.append({
                'nbt': book_nbt,
                'slot': slot_num,
                'pages': len(volume_pages),
                'volume': f"{vol_num}/{total_volumes}",
                'title': volume_title
            })
            slot_num += 1

            # Move to next volume
            current_start = actual_end

    return books

def generate_spot_check_report():
    """Generate report of verses needing manual in-game verification"""
    from datetime import datetime

    lines = []
    lines.append("="*70)
    lines.append("QURAN BOOK GENERATOR - SPOT CHECK REPORT")
    lines.append("="*70)
    lines.append(f"\nGenerated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"Total verses flagged: {len(verses_for_review)}")
    lines.append(f"Total verses split: {len(split_verses)}")
    lines.append(f"Total overflow words: {len(overflow_words)}\n")

    # High line count verses
    lines.append("-"*70)
    lines.append("VERSES APPROACHING LINE LIMIT (10+ lines)")
    lines.append("-"*70)
    high_line = [v for v in verses_for_review if v['reason'] == 'high_line_count']
    high_line.sort(key=lambda x: (x['chapter'], int(x['verse'])))

    for v in high_line:
        lines.append(f"  Ch {v['chapter']:3d}, Verse {v['verse']:3s}: {v['lines']:2d} lines")

    lines.append(f"\nTotal: {len(high_line)} verses\n")

    # Split verses
    lines.append("-"*70)
    lines.append("SPLIT VERSES (with continuation markers)")
    lines.append("-"*70)

    # Show all split verses sorted by chapter and verse
    for (ch, verse_num), chunk_lines in sorted(split_verses.items()):
        total_lines = sum(chunk_lines)
        max_chunk = max(chunk_lines)
        lines.append(f"  Ch {ch:3d}, Verse {verse_num:>3s}: {len(chunk_lines)} chunks, "
                    f"{total_lines} total lines (max chunk: {max_chunk} lines)")

    lines.append(f"\nTotal: {len(split_verses)} verses split\n")

    # High chunk lines (chunks approaching limit)
    high_chunks = [v for v in verses_for_review if v['reason'] == 'high_chunk_lines']
    if high_chunks:
        lines.append("-"*70)
        lines.append("CHUNKS APPROACHING LIMIT (10+ lines)")
        lines.append("-"*70)
        lines.append("(These individual chunks are close to the 12-line page limit)")
        high_chunks.sort(key=lambda x: (x['chapter'], int(x['verse'])))

        for v in high_chunks:
            lines.append(f"  Ch {v['chapter']:3d}, Verse {v['verse']:3s}: chunk with {v['lines']:2d} lines")

        lines.append(f"\nTotal: {len(high_chunks)} high chunks\n")

    # Overflow words (if any)
    if overflow_words:
        lines.append("-"*70)
        lines.append("OVERFLOW WORDS (exceed 114 pixels)")
        lines.append("-"*70)
        for word, pixels in sorted(overflow_words.items()):
            lines.append(f"  '{word}': {pixels} pixels")
        lines.append(f"\nTotal: {len(overflow_words)} words\n")

    lines.append("="*70)

    return '\n'.join(lines)

def save_spot_check_report():
    """Save spot-check report to file"""
    report = generate_spot_check_report()
    with open('spot_check_report.txt', 'w', encoding='utf-8') as f:
        f.write(report)
    print(f"\n[OK] Spot-check report saved to: spot_check_report.txt")
    print(f"[INFO] {len(verses_for_review)} verses flagged for review")

def main():
    print("=== Quran to Minecraft Books Generator ===\n")

    # Create output directory
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # Download surah metadata
    print("Downloading chapter metadata...")
    metadata_path = os.path.join(OUTPUT_DIR, "surah.json")
    if not download_file(f"{BASE_URL}/surah.json", metadata_path):
        print("Failed to download metadata. Exiting.")
        return

    # Load metadata
    with open(metadata_path, 'r', encoding='utf-8') as f:
        chapters_metadata = json.load(f)

    print(f"\nDownloading {len(chapters_metadata)} chapters...\n")

    # Download all English translations
    translations = {}
    for chapter in chapters_metadata:
        chapter_num = int(chapter['index'])
        filepath = os.path.join(OUTPUT_DIR, f"en_translation_{chapter_num}.json")
        url = f"{BASE_URL}/translation/en/en_translation_{chapter_num}.json"

        if download_file(url, filepath):
            with open(filepath, 'r', encoding='utf-8') as f:
                translations[chapter_num] = json.load(f)

    print(f"\n[OK] Downloaded {len(translations)} chapters\n")
    print("Generating book commands...\n")

    # Generate book NBT data
    commands = []
    commands.append("# Quran Book NBT Data for Minecraft 1.21.10")
    commands.append("# Generated from https://github.com/semarketir/quranjson\n")
    commands.append("# This file contains book NBT data only (no command wrappers)")
    commands.append("# Use these NBT strings in your own data pack boilerplate")
    commands.append("# Long chapters are split into multiple volumes (100 page limit)")
    commands.append("# Each book is labeled with its slot number\n")
    commands.append("# " + "="*70 + "\n")

    current_slot = 0
    total_books = 0

    for chapter in chapters_metadata:
        chapter_num = int(chapter['index'])

        if chapter_num not in translations:
            print(f"[WARN] Skipping chapter {chapter_num} - translation not found")
            continue

        translation = translations[chapter_num]

        # Get chapter info
        chapter_name = chapter['title']
        verse_count = chapter['count']
        place = chapter['place']
        verses = translation.get('verse', {})

        # Split into pages
        pages = split_into_pages(verses, chapter_name, chapter_num, verse_count, place)

        # Validate page sizes (after escaping)
        for i, page in enumerate(pages):
            if len(page) > 256:
                print(f"[WARNING] Chapter {chapter_num} page {i+1} exceeds limit: {len(page)} chars")

        # Generate book NBT - may return multiple volumes
        books = generate_book_nbt(chapter_name, chapter_num, pages, current_slot, verse_count, place)

        # Add header
        if len(books) == 1:
            print(f"Processing: {chapter_num}. {chapter_name} ({verse_count} verses, {len(pages)} pages)")
            commands.append(f"# {chapter_num}. {chapter_name} - {verse_count} verses - {len(pages)} pages")
        else:
            print(f"Processing: {chapter_num}. {chapter_name} ({verse_count} verses, {len(pages)} pages, {len(books)} volumes)")
            commands.append(f"# {chapter_num}. {chapter_name} - {verse_count} verses - {len(pages)} pages - {len(books)} volumes")

        # Add all book NBT data
        for book in books:
            commands.append(f"# Slot {book['slot']}: {book['title']}")
            commands.append(book['nbt'])
            total_books += 1

        commands.append("")

        # Update slot counter
        current_slot += len(books)

    # Generate spot-check report
    save_spot_check_report()

    # Write NBT data to file
    output_path = OUTPUT_FILE
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(commands))

    print(f"\n[OK] Complete! Generated {total_books} books from {len(chapters_metadata)} chapters")
    print(f"[OK] NBT data saved to: {output_path}")
    print(f"[OK] JSON files saved to: {OUTPUT_DIR}/")
    print(f"\nNote: Long chapters are split into volumes (100 page limit per book)")
    print("\nTo use:")
    print("1. Copy the NBT strings from the output file")
    print("2. Plug them into your data pack boilerplate")
    print(f"3. Total books: {total_books}")
    print(f"4. Total slots needed: {total_books}")

if __name__ == "__main__":
    main()
