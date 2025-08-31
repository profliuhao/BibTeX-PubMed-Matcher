# Script Comparison: BibTeX PubMed Enhancer

This repository contains two versions of the PubMed ID enhancement script, each with different approaches to handling your BibTeX files.

## Quick Decision Guide

**Use `pubmed_matcher.py` if:**
- You don't care about preserving original formatting
- You want cleaner, standardized BibTeX output
- You prefer faster processing
- You're okay with losing comments

**Use `pubmed_matcher_preserve_structure.py` if:**
- You need to preserve original file structure and formatting
- Your .bib file has important comments that must stay in place
- You're working with collaborative files where structure matters
- You want surgical modifications only to matched entries

---

## Script 1: `pubmed_matcher.py` (Standard Version)

### How it works:
- Uses `bibtexparser` library to fully parse the BibTeX file
- Reconstructs the entire file in standardized format
- Adds note fields with PubMed IDs

### Pros:
- ✅ Robust parsing handles malformed entries
- ✅ Cleaner, standardized output format
- ✅ Faster processing
- ✅ Better error handling for complex BibTeX files

### Cons:
- ❌ **Reorganizes file structure** - entries may be reordered
- ❌ **Loses comments** - all comments are removed
- ❌ **Normalizes formatting** - original spacing/style lost
- ❌ **May change field order** within entries

### Example Input:
```bibtex
% This is an important comment about conference papers
@article{smith2023,
  title={Machine Learning in Medicine},
  author={Smith, John},
  year={2023},
  % Personal note: need to read this
  journal={Nature}
}

% Another comment here
@article{doe2022,
  title={AI Applications},
  author={Doe, Jane},
  year={2022}
}
```

### Example Output:
```bibtex
@article{doe2022,
  author = {Doe, Jane},
  title = {AI Applications},
  year = {2022},
  note = {PMID: 12345678.}
}

@article{smith2023,
  author = {Smith, John},
  journal = {Nature},
  title = {Machine Learning in Medicine},
  year = {2023},
  note = {PMID: 87654321.}
}
```

---

## Script 2: `pubmed_matcher_preserve_structure.py` (Structure-Preserving Version)

### How it works:
- Uses regex to identify BibTeX entries without full parsing
- Makes surgical modifications only to matched entries
- Preserves everything else exactly as-is

### Pros:
- ✅ **Preserves original structure** - exact order maintained
- ✅ **Keeps all comments** - in their original positions
- ✅ **Maintains formatting** - spacing, indentation preserved
- ✅ **Surgical changes only** - unmatched entries untouched
- ✅ **Perfect for collaboration** - minimal diff changes

### Cons:
- ❌ More complex regex-based parsing
- ❌ May struggle with very malformed BibTeX entries
- ❌ Slightly slower due to string manipulation
- ❌ Less robust error handling for edge cases

### Example Input:
```bibtex
% This is an important comment about conference papers
@article{smith2023,
  title={Machine Learning in Medicine},
  author={Smith, John},
  year={2023},
  % Personal note: need to read this
  journal={Nature}
}

% Another comment here
@article{doe2022,
  title={AI Applications},
  author={Doe, Jane},
  year={2022}
}
```

### Example Output:
```bibtex
% This is an important comment about conference papers
@article{smith2023,
  title={Machine Learning in Medicine},
  author={Smith, John},
  year={2023},
  % Personal note: need to read this
  journal={Nature},
  note={PMID: 87654321.}
}

% Another comment here
@article{doe2022,
  title={AI Applications},
  author={Doe, Jane},
  year={2022},
  note={PMID: 12345678.}
}
```

---

## Usage Comparison

### Standard Version:
```bash
python pubmed_matcher.py --input refs.bib --email your@email.com
```

### Structure-Preserving Version:
```bash
python pubmed_matcher_preserve_structure.py --input refs.bib --email your@email.com
```

Both scripts use identical:
- Command line arguments
- Search strategies
- Similarity scoring
- Rate limiting
- NCBI API integration

---

## Performance Comparison

| Feature | Standard | Structure-Preserving |
|---------|----------|---------------------|
| **Speed** | Faster | Slightly slower |
| **Memory Usage** | Lower | Higher |
| **Large Files (1000+ entries)** | Better | Good |
| **Malformed Entries** | More robust | Less robust |
| **Output Size** | Smaller (normalized) | Same as input |

---

## Use Case Recommendations

### For Academic Writing:
- **Individual research**: Either script works fine
- **Team collaboration**: Use structure-preserving version
- **Journal submission**: Standard version for clean formatting

### For Different File Types:
- **Clean, well-formatted .bib files**: Standard version
- **Files with important comments**: Structure-preserving version
- **Generated from reference managers**: Standard version
- **Hand-curated bibliographies**: Structure-preserving version

### For Overleaf Integration:
- **Personal projects**: Either works
- **Shared projects**: Structure-preserving (minimizes conflicts)
- **Template-based writing**: Standard version

---

## File Naming Convention

The structure-preserving version uses a different default output name to avoid confusion:

- Standard version: `output_with_pmids.bib`
- Structure-preserving version: `output_with_pmids_preserved.bib`

---

## Which Should You Choose?

**Most users should start with the structure-preserving version** (`pubmed_matcher_preserve_structure.py`) because:

1. It's safer - you won't lose important comments or formatting
2. Better for version control - shows only actual changes
3. Maintains your original organization and style
4. Can always fall back to standard version if needed

**Only use the standard version if:**
- Your .bib file has formatting issues that need cleanup
- You specifically want normalized, standardized output
- You're having parsing errors with the structure-preserving version
