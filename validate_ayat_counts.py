import json
import re

def extract_verse_numbers_from_nbt(nbt_file):
    """Extract all verse numbers from the generated NBT file"""
    chapter_verses = {}
    current_chapter = None

    with open(nbt_file, 'r', encoding='utf-8') as f:
        for line in f:
            # Check for chapter header comments
            if line.startswith('# ') and ' verses - ' in line:
                # Format: "# 2. Al-Baqara - 286 verses - 337 pages - 4 volumes"
                match = re.match(r'# (\d+)\. (.+?) - (\d+) verses', line)
                if match:
                    chapter_num = int(match.group(1))
                    chapter_name = match.group(2)
                    expected_count = int(match.group(3))
                    current_chapter = chapter_num
                    chapter_verses[chapter_num] = {
                        'name': chapter_name,
                        'expected': expected_count,
                        'found_verses': set()
                    }

            # Extract verse numbers from the NBT pages
            elif current_chapter and '"text":"' in line:
                # Find all verse patterns: "123. " or "123. (continued)"
                # Verse format: "123. Some text..." or "123. (continued) text..."
                # In the NBT file, newlines are escaped as \\n
                # Verses can appear at start of page or after \\n\\n separator
                verse_matches = re.findall(r'(\d+)\.\s+(?:\(continued\)\s+)?', line)
                for verse_num_str in verse_matches:
                    verse_num = int(verse_num_str)
                    # Filter out verse 0 which appears in Bismillah
                    if verse_num > 0:
                        chapter_verses[current_chapter]['found_verses'].add(verse_num)

    return chapter_verses

def validate_ayat_counts(metadata_file, nbt_file):
    """Validate that all verses are present in the generated books"""
    print("=== Validating Ayat Counts ===\n")

    # Load official metadata
    with open(metadata_file, 'r', encoding='utf-8') as f:
        metadata = json.load(f)

    # Extract verses from generated NBT
    chapter_verses = extract_verse_numbers_from_nbt(nbt_file)

    # Validate each chapter
    all_valid = True
    issues = []

    for chapter in metadata:
        chapter_num = int(chapter['index'])
        chapter_name = chapter['title']
        expected_count = chapter['count']

        if chapter_num not in chapter_verses:
            issues.append(f"Chapter {chapter_num} ({chapter_name}) - NOT FOUND in output")
            all_valid = False
            continue

        found_verses = chapter_verses[chapter_num]['found_verses']
        actual_count = len(found_verses)

        # Check if counts match
        if actual_count != expected_count:
            issues.append(f"Chapter {chapter_num} ({chapter_name}) - Expected {expected_count} verses, found {actual_count}")
            all_valid = False

            # Find missing verses
            expected_verses = set(range(1, expected_count + 1))
            missing = expected_verses - found_verses
            extra = found_verses - expected_verses

            if missing:
                issues.append(f"  -> Missing verses: {sorted(missing)}")
            if extra:
                issues.append(f"  -> Extra verses: {sorted(extra)}")
        else:
            # Verify all verse numbers are sequential
            expected_verses = set(range(1, expected_count + 1))
            if found_verses != expected_verses:
                missing = expected_verses - found_verses
                extra = found_verses - expected_verses
                issues.append(f"Chapter {chapter_num} ({chapter_name}) - Count matches but verse numbers don't match")
                all_valid = False
                if missing:
                    issues.append(f"  -> Missing verses: {sorted(missing)}")
                if extra:
                    issues.append(f"  -> Extra verses: {sorted(extra)}")

    # Print results
    if all_valid:
        print("[OK] SUCCESS! All chapters have correct ayat counts")
        print(f"[OK] Validated {len(metadata)} chapters")
        print(f"[OK] Total ayat: {sum(c['count'] for c in metadata)}")
    else:
        print("[ERROR] VALIDATION FAILED\n")
        print("Issues found:")
        for issue in issues:
            print(f"  {issue}")

    return all_valid

def validate_line_counts(nbt_file):
    """Validate no page exceeds 12-line limit"""
    print("\n=== Validating Line Counts ===\n")

    # Import functions from generator
    import sys
    sys.path.insert(0, '.')
    from generate_quran_books import count_rendered_lines

    with open(nbt_file, 'r', encoding='utf-8') as f:
        content = f.read()

    # Extract all pages (format: {"text":"..."})
    pages = re.findall(r'\{"text":"[^"]*"\}', content)
    violations = []

    for i, page in enumerate(pages):
        match = re.search(r'"text":"([^"]*)"', page)
        if match:
            # Unescape the text (\\n -> \n)
            text = match.group(1).replace('\\\\n', '\n')
            lines = count_rendered_lines(text)

            if lines and lines > 12:
                violations.append({'page': i+1, 'lines': lines})

    if violations:
        print(f"[ERROR] {len(violations)} pages exceed 12 lines!")
        for v in violations[:10]:  # Show first 10 violations
            print(f"  Page {v['page']}: {v['lines']} lines")
        if len(violations) > 10:
            print(f"  ... and {len(violations) - 10} more")
        return False

    print(f"[OK] All {len(pages)} pages within 12-line limit")
    return True

if __name__ == "__main__":
    metadata_file = "quran_data/surah.json"
    nbt_file = "quran_books_nbt.txt"

    ayat_valid = validate_ayat_counts(metadata_file, nbt_file)
    line_valid = validate_line_counts(nbt_file)

    if ayat_valid and line_valid:
        print("\n[OK] ===== ALL VALIDATIONS PASSED! =====")
    else:
        print("\n[ERROR] ===== VALIDATION FAILED! =====")
