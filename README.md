# BibTeX PubMed Enhancer

Automatically enrich your BibTeX citations with PubMed IDs (PMIDs) and PMC IDs using intelligent title and author matching.

## 🚀 Quick Start

**For most users (preserves original structure):**
```bash
python pubmed_matcher_preserve_structure.py --input references.bib --email your@email.com
```

**For clean, standardized output:**
```bash
python pubmed_matcher.py --input references.bib --email your@email.com
```

## 📋 Two Versions Available

| Feature | Standard Version | Structure-Preserving Version |
|---------|------------------|----------------------------|
| **File** | `pubmed_matcher.py` | `pubmed_matcher_preserve_structure.py` |
| **Comments** | ❌ Removed | ✅ Preserved |
| **Formatting** | ❌ Standardized | ✅ Original maintained |
| **Entry Order** | ❌ May change | ✅ Exact order preserved |
| **Recommended for** | Clean files, standardization | Collaboration, important comments |

**👉 Most users should use the structure-preserving version** - see [SCRIPT_COMPARISON.md](SCRIPT_COMPARISON.md) for detailed differences.

## Key Use Cases

- **Overleaf Integration**: Enhance `.bib` files used in Overleaf projects with PubMed IDs
- **Systematic Reviews**: Automatically link references to PubMed for meta-analysis workflows
- **Journal Submissions**: Meet journal requirements for PubMed ID inclusion
- **Reference Management**: Upgrade existing bibliographies with standardized medical database links
- **Conference Papers**: Works with conference papers, preprints, and journal articles

## Features

- ✅ **Smart Matching**: Uses title and first author for accurate identification
- ✅ **Multiple Search Strategies**: Falls back through increasingly permissive search approaches
- ✅ **PubMed + PMC Support**: Retrieves both PubMed IDs (PMIDs) and PMC IDs when available
- ✅ **Citation-Ready Format**: Adds IDs to `note` field for proper rendering in citation styles
- ✅ **Structure Preservation**: Optional mode preserves comments, formatting, and entry order
- ✅ **Flexible Queries**: Works without requiring journal fields (perfect for conference papers)
- ✅ **Rate Limited**: Respects NCBI usage guidelines with built-in delays
- ✅ **Similarity Scoring**: Configurable matching thresholds to balance precision vs. recall
- ✅ **Batch Processing**: Handles entire `.bib` files automatically
- ✅ **Safe Operation**: Creates new output file, preserves original

## Output Format

The script adds PubMed and PMC IDs to the `note` field because:

- **Citation Style Compatibility**: Most LaTeX/Overleaf citation styles render the `note` field
- **Universal Support**: Works with any bibliography style (APA, IEEE, Nature, etc.)
- **Professional Format**: Follows academic convention for including database identifiers
- **Existing Notes**: Preserves and appends to any existing note content

### Handling Existing Notes

If an entry already has a note field:
```bibtex
note={This is an important paper}
```

The script will append the IDs:
```bibtex
note={This is an important paper; PMID: 12345678; PMCID: PMC9876543.}
```

## Installation

### Prerequisites

```bash
pip install biopython bibtexparser
```

### Download

```bash
git clone https://github.com/yourusername/bibtex-pubmed-enhancer.git
cd bibtex-pubmed-enhancer
```

## Usage Guide

### Structure-Preserving Version (Recommended)

Maintains original formatting, comments, and entry order:

```bash
# Basic usage
python pubmed_matcher_preserve_structure.py --input references.bib --email your@email.com

# Advanced options
python pubmed_matcher_preserve_structure.py \
  --input references.bib \
  --output enhanced_references.bib \
  --email your@email.com \
  --threshold 0.6 \
  --delay 1.0
```

### Standard Version

Creates clean, standardized output (removes comments and formatting):

```bash
# Basic usage  
python pubmed_matcher.py --input references.bib --email your@email.com

# Advanced options
python pubmed_matcher.py \
  --input references.bib \
  --output enhanced_references.bib \
  --email your@email.com \
  --threshold 0.6 \
  --delay 1.0
```

## Example

### Before Enhancement

```bibtex
@article{smith2023ai,
  title={Large Language Models in Healthcare: A Comprehensive Review},
  author={Smith, John and Doe, Jane and Johnson, Bob},
  journal={Nature Medicine},
  volume={29},
  number={3},
  pages={123--135},
  year={2023}
}
```

### After Enhancement

```bibtex
@article{smith2023ai,
  title={Large Language Models in Healthcare: A Comprehensive Review},
  author={Smith, John and Doe, Jane and Johnson, Bob},
  journal={Nature Medicine},
  volume={29},
  number={3},
  pages={123--135},
  year={2023},
  note={PMID: 36789012; PMCID: PMC9876543.}
}
```

## Command Line Options

| Option | Short | Default | Description |
|--------|-------|---------|-------------|
| `--input` | `-i` | `input.bib` | Input BibTeX file path |
| `--output` | `-o` | `output_with_pmids.bib` | Output BibTeX file path |
| `--email` | `-e` | - | Your email (required by NCBI) |
| `--threshold` | `-t` | `0.5` | Similarity threshold (0.0-1.0) |
| `--delay` | `-d` | `1.0` | Delay between requests (seconds) |

## Search Strategies

The script uses three progressively more permissive search strategies:

1. **Title + Author** (most precise): `Title[Title] AND LastName[Author]`
2. **Flexible** (balanced): Adds optional year filter
3. **Title Only** (most permissive): `Title[Title]`

## Similarity Thresholds

- **0.3-0.4**: Maximum matches, some false positives possible
- **0.5-0.6**: **Recommended balance** of accuracy and coverage
- **0.7-0.8**: Conservative, high precision but may miss valid matches

## NCBI Configuration

### Email Requirement
NCBI requires an email address for all API access. Provide it via:
- Command line: `--email your@email.com`
- Interactive prompt when running the script
- Edit the script directly: `Entrez.email = "your@email.com"`

### Optional: API Key (Recommended)
For better rate limits and reliability:

1. Create free account at https://www.ncbi.nlm.nih.gov/account/
2. Generate API key in account settings
3. Add to script: `Entrez.api_key = "your_api_key"`

**Benefits**: 10 requests/second vs 3 requests/second, higher burst limits

## Overleaf Workflow

### Step 1: Download your .bib file from Overleaf
1. In Overleaf, go to your project
2. Download the `.bib` file from your file tree

### Step 2: Enhance with PubMed IDs
```bash
python pubmed_matcher.py --input overleaf_refs.bib --email your@email.com
```

### Step 3: Upload back to Overleaf
1. Replace the original `.bib` file in Overleaf with `output_with_pmids.bib`
2. Your references now include PubMed and PMC IDs in the `note` field
3. When you compile your document, citations will display the PubMed IDs

### Citation Rendering Example

With most citation styles, your references will appear like:

**Nature style**: Smith, J., Doe, J. & Johnson, B. Large Language Models in Healthcare: A Comprehensive Review. *Nature Medicine* **29**, 123–135 (2023). PMID: 36789012; PMCID: PMC9876543.

**APA style**: Smith, J., Doe, J., & Johnson, B. (2023). Large Language Models in Healthcare: A Comprehensive Review. *Nature Medicine*, *29*(3), 123-135. PMID: 36789012; PMCID: PMC9876543.

## Troubleshooting

### No Matches Found
- Try lowering threshold: `--threshold 0.4`
- Check that titles and authors are complete in your `.bib` file
- Verify entries are for papers actually in PubMed (excludes some conferences/preprints)

### Rate Limiting
- Increase delay: `--delay 2.0`
- Get NCBI API key for higher limits
- Process in smaller batches

### Missing Fields
- Script skips entries without titles
- Author field recommended but not required
- Journal field not required (great for conference papers)

## Performance

- **Small libraries** (<50 refs): ~1-2 minutes
- **Medium libraries** (50-200 refs): ~5-10 minutes  
- **Large libraries** (200+ refs): Consider getting NCBI API key

Processing time: ~2-3 seconds per reference with default settings.

## Contributing

Contributions welcome! Areas for enhancement:

- **Additional databases**: Scopus, Web of Science integration
- **DOI matching**: Cross-reference with DOI databases
- **GUI interface**: Desktop application for non-technical users
- **Batch optimization**: Parallel processing for large files
- **Quality metrics**: Enhanced similarity scoring algorithms

### Development Setup

```bash
git clone https://github.com/yourusername/bibtex-pubmed-enhancer.git
cd bibtex-pubmed-enhancer
pip install -r requirements.txt
python -m pytest tests/  # Run tests
```

## License

MIT License - see [LICENSE](LICENSE) file for details.

## Citation

If you use this tool in your research, please consider citing:

```bibtex
@software{bibtex_pubmed_enhancer,
  title={BibTeX PubMed Enhancer: Automated Citation Enhancement Tool},
  url={https://github.com/yourusername/bibtex-pubmed-enhancer},
  year={2025}
}
```

## Acknowledgments

- Built with [Biopython](https://biopython.org/) for NCBI Entrez API access
- Uses [bibtexparser](https://bibtexparser.readthedocs.io/) for BibTeX file handling
- Thanks to NCBI for providing free access to PubMed database

---

**Questions?** Open an issue or contact [liuha@montclair.edu](mailto:liuha@montclair.edu)