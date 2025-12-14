#!/usr/bin/env python3
"""
Generate Minecraft MCFunction for Complete Quran
Converts 114 Surah command files into a single mcfunction that creates a chest with shulkers containing all books.
"""

import os
import re
from pathlib import Path
from dataclasses import dataclass
from typing import List, Tuple


# ========== DATA STRUCTURES ==========

@dataclass
class Book:
    surah_number: int
    surah_name: str
    book_index: int  # 0 for single-book, 1-N for multi-book
    total_books: int
    title: str
    author: str
    pages: List[str]  # Raw page content with escaping preserved


@dataclass
class Shulker:
    slot_in_chest: int  # 0-26
    color: str
    name: str  # "Surahs X-Y"
    books: List[Book]

    def __init__(self, slot: int, color: str):
        self.slot_in_chest = slot
        self.color = color
        self.name = ""
        self.books = []


# ========== CONFIGURATION ==========

SHULKER_COLORS = [
    "black", "red", "white", "gray", "brown",
    "orange", "yellow", "lime", "green", "cyan",
    "light_blue", "blue", "purple", "magenta", "pink"
]

CHEST_PLACEMENT_TEMPLATE = """# --- PLACE CHEST FACING PLAYER ---

# This function places a chest one block in front of the player,
# oriented to face the player based on their current facing direction.

# Facing SOUTH (player looking south)
execute as @s if entity @s[y_rotation=-45..45] anchored feet positioned ^ ^ ^1 run setblock ~ ~1 ~ chest[facing=north]

# Facing WEST (player looking west)
execute as @s if entity @s[y_rotation=-135..-45] anchored feet positioned ^ ^ ^1 run setblock ~ ~1 ~ chest[facing=west]

# Facing NORTH (player looking north)
execute as @s if entity @s[y_rotation=135..180] anchored feet positioned ^ ^ ^1 run setblock ~ ~1 ~ chest[facing=south]
execute as @s if entity @s[y_rotation=-180..-135] anchored feet positioned ^ ^ ^1 run setblock ~ ~1 ~ chest[facing=south]

# Facing EAST (player looking east)
execute as @s if entity @s[y_rotation=45..135] anchored feet positioned ^ ^ ^1 run setblock ~ ~1 ~ chest[facing=east]


# -----------------------------------------------------------
# SHULKERS WITH QURAN BOOKS
# -----------------------------------------------------------"""


# ========== PARSING FUNCTIONS ==========

def parse_pages_from_nbt(pages_text: str) -> List[str]:
    """
    Parse new page format from NBT.
    Input: [{"text":"page1","color":"dark_green"},{"text":"page2"}]
    Output: ["page1", "page2"]
    """
    pages = []

    # Match all {"text":"..."} or {"text":"...","color":"..."} patterns
    # This regex captures the text content from each page object
    # Use a more flexible pattern that handles escaped characters properly
    pattern = r'\{"text":"((?:[^"\\]|\\.)*?)"(?:,"color":"[^"]*")?\}'

    matches = re.finditer(pattern, pages_text)
    for match in matches:
        page_text = match.group(1)
        pages.append(page_text)

    return pages


def parse_nbt_file(filepath: Path) -> List[Book]:
    """Parse the single NBT file containing all books with comment headers"""
    books = []

    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    # Split by lines to process headers and NBT data
    lines = content.split('\n')

    i = 0
    while i < len(lines):
        line = lines[i].strip()

        # Look for Surah header like "# 1. Al-Fatiha - 7 verses - 4 pages"
        if line.startswith('# ') and not line.startswith('# ='):
            surah_match = re.match(r'#\s+(\d+)\.\s+(.+?)\s+-\s+(\d+)\s+verses?\s+-\s+(\d+)\s+pages?(?:\s+-\s+(\d+)\s+volumes?)?', line)

            if surah_match:
                surah_number = int(surah_match.group(1))
                surah_name = surah_match.group(2)
                total_volumes = int(surah_match.group(5)) if surah_match.group(5) else 1

                # Now scan forward to find ALL slot entries for this Surah
                # Keep going until we hit the next Surah header
                i += 1
                while i < len(lines):
                    current_line = lines[i].strip()

                    # Stop if we hit the next Surah header
                    if current_line.startswith('# ') and re.match(r'#\s+\d+\.', current_line):
                        # Don't increment i - let outer loop process this header
                        i -= 1
                        break

                    # Look for Slot header
                    if current_line.startswith('# Slot'):
                        slot_match = re.match(r'#\s+Slot\s+\d+:\s+(.+?)(?:\s+Vol\s+(\d+)/(\d+))?$', current_line)

                        if slot_match:
                            title = slot_match.group(1)
                            if slot_match.group(2):  # Has volume info
                                book_index = int(slot_match.group(2))
                                total_books = int(slot_match.group(3))
                            else:
                                book_index = 0
                                total_books = 1

                            # Next line should be the NBT data
                            i += 1
                            if i < len(lines):
                                nbt_line = lines[i].strip()

                                if nbt_line.startswith('written_book['):
                                    try:
                                        # Extract NBT content
                                        nbt_start = nbt_line.find('written_book_content={')
                                        nbt_end = nbt_line.rfind('}]')

                                        if nbt_start != -1 and nbt_end != -1:
                                            nbt_content = nbt_line[nbt_start + len('written_book_content={'):nbt_end]

                                            # Extract title from NBT
                                            title_match = re.search(r'title:"([^"]*)"', nbt_content)
                                            if title_match:
                                                nbt_title = title_match.group(1)
                                            else:
                                                nbt_title = title

                                            # Extract author
                                            author_match = re.search(r'author:"([^"]*)"', nbt_content)
                                            author = author_match.group(1) if author_match else "The Quran"

                                            # Extract pages
                                            pages_start = nbt_content.find('pages:[')

                                            if pages_start != -1:
                                                # Extract everything from pages:[ to the end
                                                pages_text = nbt_content[pages_start + len('pages:['):]
                                                # Remove trailing ]
                                                if pages_text.endswith(']'):
                                                    pages_text = pages_text[:-1]
                                                pages = parse_pages_from_nbt(pages_text)

                                                # Determine book index and total from title if not already set
                                                vol_match = re.search(r'Vol\s+(\d+)/(\d+)', nbt_title)
                                                if vol_match:
                                                    book_index = int(vol_match.group(1))
                                                    total_books = int(vol_match.group(2))

                                                book = Book(
                                                    surah_number=surah_number,
                                                    surah_name=surah_name,
                                                    book_index=book_index,
                                                    total_books=total_books,
                                                    title=nbt_title,
                                                    author=author,
                                                    pages=pages
                                                )
                                                books.append(book)

                                    except Exception as e:
                                        print(f"Error parsing NBT for Surah {surah_number}: {e}")

                    i += 1

        i += 1

    return books


# ========== DISTRIBUTION FUNCTIONS ==========

def distribute_books_to_shulkers(books: List[Book]) -> List[Shulker]:
    """
    Distribute books to shulkers with these rules:
    - Max 27 books per shulker
    - Keep multi-volume Surahs together (don't split)
    """
    shulkers = []
    current_shulker = None
    surah_start = None
    surah_end = None

    i = 0
    while i < len(books):
        book = books[i]

        # Determine how many books this Surah has
        volumes_in_surah = book.total_books

        # Create first shulker if needed
        if current_shulker is None:
            slot = len(shulkers)
            color = SHULKER_COLORS[slot % len(SHULKER_COLORS)]
            current_shulker = Shulker(slot, color)
            surah_start = None
            surah_end = None

        # Calculate space left in current shulker
        space_left = 27 - len(current_shulker.books)

        # Check if this Surah fits in current shulker
        if volumes_in_surah <= space_left:
            # Fits! Add all volumes to current shulker
            for j in range(volumes_in_surah):
                if i + j < len(books):
                    current_shulker.books.append(books[i + j])

            # Update range tracking
            if surah_start is None:
                surah_start = book.surah_number
            surah_end = book.surah_number

            i += volumes_in_surah
        else:
            # Doesn't fit - finalize current shulker and start new one
            if current_shulker.books:
                current_shulker.name = f"Surahs {surah_start}-{surah_end}"
                shulkers.append(current_shulker)

            # Start new shulker (don't increment i - retry with new shulker)
            slot = len(shulkers)
            color = SHULKER_COLORS[slot % len(SHULKER_COLORS)]
            current_shulker = Shulker(slot, color)
            surah_start = None
            surah_end = None

    # Finalize last shulker
    if current_shulker and current_shulker.books:
        current_shulker.name = f"Surahs {surah_start}-{surah_end}"
        shulkers.append(current_shulker)

    return shulkers


# ========== NBT CONVERSION FUNCTIONS ==========

def escape_for_nbt(text: str) -> str:
    """
    Ensure text is properly escaped for NBT.
    The text should already have proper escaping from source files, but we may need to handle quotes.
    """
    # Text already has \n, \", etc. from source - preserve as-is
    # Only escape unescaped quotes if needed
    return text


def create_book_nbt(book: Book) -> str:
    """
    Create NBT string for a book in 1.20+ component format.
    Returns minified NBT string suitable for mcfunction.
    """
    # Convert pages to new format: [{raw:"page1"},{raw:"page2"},...]
    pages_nbt = []
    for page in book.pages:
        # Escape the page content for NBT
        escaped_page = escape_for_nbt(page)
        pages_nbt.append(f'{{raw:"{escaped_page}"}}')

    pages_str = '[' + ','.join(pages_nbt) + ']'

    # Create complete NBT structure
    nbt = f'''{{id:"minecraft:written_book",count:1,components:{{"minecraft:written_book_content":{{pages:{pages_str},title:{{raw:"{book.title}"}},author:"{book.author}",resolved:1b}}}}}}'''

    return nbt


# ========== MCFUNCTION GENERATION ==========

def generate_mcfunction(shulkers: List[Shulker], output_path: Path):
    """Generate the complete mcfunction file"""
    lines = []

    # Add chest placement template
    lines.append(CHEST_PLACEMENT_TEMPLATE)
    lines.append("")

    # Generate commands for each shulker
    for shulker in shulkers:
        lines.append(f"# {shulker.name}")

        # Place shulker in chest
        lines.append(f'execute as @s anchored feet positioned ^ ^ ^1 run item replace block ~ ~1 ~ container.{shulker.slot_in_chest} with minecraft:{shulker.color}_shulker_box 1')

        # Add books to shulker
        for book_slot, book in enumerate(shulker.books):
            book_nbt = create_book_nbt(book)
            cmd = f'execute as @s anchored feet positioned ^ ^ ^1 run data modify block ~ ~1 ~ Items[{{Slot:{shulker.slot_in_chest}b}}].components."minecraft:container" append value {{slot:{book_slot}b,item:{book_nbt}}}'
            lines.append(cmd)

        lines.append("")

    # Add shulker naming section
    lines.append("# Name shulkers")
    for shulker in shulkers:
        lines.append(f'execute as @s anchored feet positioned ^ ^ ^1 run data modify block ~ ~1 ~ Items[{{Slot:{shulker.slot_in_chest}b}}].components."minecraft:custom_name" set value \'"{shulker.name}"\'')

    # Write to file
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))

    print(f"[OK] Generated {output_path}")


# ========== MAIN ENTRY POINT ==========

def main():
    print("=== Quran MCFunction Generator ===\n")

    # Configuration
    nbt_file = Path(r"C:\Users\Aaron\Desktop\Minecraft Data Pack\quran_books_nbt.txt")
    output_file = Path("quran.mcfunction")

    if not nbt_file.exists():
        print(f"Error: NBT file not found: {nbt_file}")
        return

    # Phase 1: Parse NBT file
    print("[1/4] Parsing NBT file...")
    books = parse_nbt_file(nbt_file)

    if not books:
        print("Error: No books were parsed!")
        return

    # Count unique Surahs
    unique_surahs = len(set(b.surah_number for b in books))
    print(f"  [OK] Extracted {len(books)} books from {unique_surahs} Surahs")

    # Phase 2: Distribute to shulkers
    print("\n[2/4] Distributing books to shulkers...")
    shulkers = distribute_books_to_shulkers(books)
    print(f"  [OK] Created {len(shulkers)} shulkers")

    for s in shulkers:
        print(f"    - {s.name}: {len(s.books)} books ({s.color} shulker)")

    # Phase 3: Generate mcfunction
    print("\n[3/4] Generating mcfunction file...")
    generate_mcfunction(shulkers, output_file)

    # Phase 4: Validate
    print("\n[4/4] Validation...")
    if output_file.exists():
        with open(output_file, 'r', encoding='utf-8') as f:
            content = f.read()

        line_count = len(content.splitlines())
        book_count = content.count('id:"minecraft:written_book"')

        print(f"  [OK] File exists: {output_file}")
        print(f"  [OK] Line count: {line_count}")
        print(f"  [OK] Books in file: {book_count}")
        print(f"  [OK] Expected books: {len(books)}")

        if book_count == len(books):
            print(f"\n[SUCCESS] All {len(books)} books included in mcfunction.")
        else:
            print(f"\n[WARNING] Book count mismatch ({book_count} vs {len(books)})")

    print(f"\nGenerated file: {output_file.absolute()}")
    print("\nNext steps:")
    print("  1. Copy quran.mcfunction to your datapack's function directory")
    print("  2. In-game: /reload")
    print("  3. Run your function to place the Quran chest")


if __name__ == "__main__":
    main()
