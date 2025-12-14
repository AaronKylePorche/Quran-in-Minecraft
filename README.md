# Quran in Minecraft - Complete Toolset

Convert the complete English translation of the Quran into Minecraft written books with pixel-perfect formatting.

## Overview

This toolset generates **133 Minecraft written books** containing all **114 chapters** and **6,236 verses** of the Quran, beautifully organized into 5 color-coded shulker boxes that fit in a single chest.

**Translation:** Talal Itani's "Clear Quran"
**Minecraft Version:** 1.20+
**Source Data:** https://github.com/semarketir/quranjson

## What This Generates

- 🔵 **133 written books** (some long chapters span multiple volumes)
- 📦 **5 shulker boxes** organized by chapter range
- 📜 **1 .mcfunction file** ready to use in your Minecraft world
- ✅ **100% complete** - all verses validated and accounted for

## 🎮 Ready to Play? Use the Pre-Built Datapack!

**Don't want to run Python scripts?** We've included a **ready-to-use Minecraft datapack** in the `QuranDataPack/` folder!

### Quick Installation (5 minutes)

1. **Download this repository** (or just the `QuranDataPack` folder)
2. **Locate your Minecraft saves folder:**
   - Windows: `%appdata%\.minecraft\saves\[YourWorldName]\datapacks\`
   - macOS: `~/Library/Application Support/minecraft/saves/[YourWorldName]/datapacks/`
   - Linux: `~/.minecraft/saves/[YourWorldName]/datapacks/`
3. **Copy the `QuranDataPack` folder** into the `datapacks` directory
4. **In Minecraft**, open your world and run: `/reload`
5. **Place the Quran chest** by running: `/function quran:placequran`

A chest will appear in front of you containing all 114 Surahs as written books!

**Minecraft Version Required:** Java Edition 1.20.5+

---

## 🛠️ Build It Yourself (Advanced)

Want to modify the books or regenerate the datapack? Follow these steps:

## Requirements

- **Python 3.6+**
- **Internet connection** (first run only - downloads Quran data)
- **Minecraft 1.20+** (for the generated .mcfunction file)

## Quick Start

### 1. Download Quran Data and Generate Books

```bash
python generate_quran_books.py
```

**What happens:**
- Downloads 114 chapter translations from GitHub (cached locally)
- Processes text using pixel-based calculations for Minecraft's variable-width font
- Splits long verses with continuation markers
- Creates multi-volume books for long chapters
- Generates `quran_books_nbt.txt` (intermediate NBT data file)

**Runtime:** ~2 minutes first run, ~10 seconds with cache

---

### 2. Validate All Verses Are Present

```bash
python validate_ayat_counts.py
```

**What it checks:**
- All 6,236 verses are present
- Verse numbering is sequential (1 to N for each chapter)
- No pages exceed the 12-line limit

**Expected output:**
```
[OK] SUCCESS! All chapters have correct ayat counts
[OK] Validated 114 chapters
[OK] Total ayat: 6236
```

---

### 3. Add Chapter Numbers (Optional)

```bash
python add_chapter_numbers.py
```

Adds chapter numbers to book titles for easier navigation:
- "Al-Fatiha" → "1. Al-Fatiha"
- "Al-Baqara Vol 1/4" → "2. Al-Baqara Vol 1/4"

---

### 4. Generate Minecraft Function File

```bash
python generate_quran_mcfunction.py
```

**Creates:** `quran.mcfunction` - Ready to use in your Minecraft data pack!

**What it does:**
- Converts NBT data to Minecraft 1.20+ component format
- Distributes books into 5 shulker boxes (max 27 books each)
- Keeps multi-volume chapters together
- Generates chest placement commands with player rotation detection

---

## Using the Datapack in Minecraft

### Option 1: Use the Pre-Built Datapack (Recommended)

Simply use the included `QuranDataPack` folder:

1. Copy `QuranDataPack` to your world's `datapacks` folder (see Quick Installation above)
2. In-game, run: `/reload`
3. Run: `/function quran:placequran`

### Option 2: Build Your Own Custom Datapack

If you've modified the books using the Python scripts:

1. Copy your generated `quran.mcfunction` to a custom datapack:
   ```
   YourDatapack/data/namespace/function/quran.mcfunction
   ```

2. In-game, run:
   ```
   /function namespace:quran
   ```

### What You Get

A chest appears in front of you containing 5 color-coded shulker boxes:
- **Black Shulker:** Chapters 1-12
- **Red Shulker:** Chapters 13-35
- **White Shulker:** Chapters 36-62
- **Gray Shulker:** Chapters 63-89
- **Brown Shulker:** Chapters 90-114

## How It Works

### Pixel-Based Text Calculation

This toolset uses **pixel-width calculation** instead of character counting because Minecraft uses a variable-width font where characters range from 2-6 pixels wide.

**Example:** "iii" = 6 pixels, "WWW" = 18 pixels (3x difference!)

The generator:
- Calculates exact pixel width for each line (114 pixel limit)
- Predicts where Minecraft will wrap text
- Splits verses at word boundaries when needed
- Ensures no page exceeds 12 lines

### Verse Splitting

558 verses are too long for a single page and get split with continuation markers:

```
282. O you who believe! When you contract a debt...
282. (continued) And let there be a scribe between you...
282. (continued) And do not fail to write it down...
```

**Never uses ellipses** - maintains authenticity of Quranic text.

## Files Generated

| File | Purpose | Size |
|------|---------|------|
| `quran_books_nbt.txt` | Intermediate NBT data | 889 KB |
| `quran_data/` | 115 JSON files (source data) | 1.2 MB |
| `spot_check_report.txt` | Verses needing verification | ~10 KB |
| `quran.mcfunction` | Final Minecraft function | 893 KB |

## Project Statistics

- **114 chapters** (Surahs)
- **6,236 verses** (ayat) - fully validated
- **133 total books** (including multi-volume chapters)
- **558 verses** split with continuation markers
- **Longest verse:** 2:282 (64 lines → 6 chunks)

## Translation & License

**Translation:** Talal Itani (Clear Quran)
**License:** Creative Commons Attribution-NonCommercial-NoDerivs
**More info:** www.ClearQuran.com

These files can be shared and distributed under the Creative Commons License.

## Troubleshooting

**Q: Validation fails with missing verses**
- Ensure you ran `generate_quran_books.py` first
- Check that `quran_data/` folder exists with all 115 JSON files

**Q: "File not found" error in generate_quran_mcfunction.py**
- The script has a hardcoded path at line 347
- Update it to: `nbt_file = Path("quran_books_nbt.txt")`

**Q: Text looks cut off in-game**
- This is expected for the 1 overflow word in the report
- Long hyphenated words wrap to their own line

## Contributing

Found an issue? Have suggestions? Feel free to open an issue or pull request!

## Acknowledgments

- **Talal Itani** for the Clear Quran translation
- **semarketir/quranjson** for providing structured Quran data
- **Minecraft community** for data pack format documentation
