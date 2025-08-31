#!/usr/bin/env python3
"""
Structure-Preserving BibTeX PubMed Enhancer
Adds PubMed IDs while preserving original file structure, comments, and formatting
"""

import re
import time
import sys
import argparse
from Bio import Entrez
from difflib import SequenceMatcher

# Set your email for NCBI Entrez (required)
Entrez.email = "your_email@example.com"  # Replace with your actual email


def clean_text(text):
    """Clean text for better matching"""
    if not text:
        return ""
    # Remove special characters, extra spaces, convert to lowercase
    text = re.sub(r'[^\w\s]', ' ', text.lower())
    text = re.sub(r'\s+', ' ', text.strip())
    return text


def extract_bibtex_entries(content):
    """Extract BibTeX entries while preserving their exact position and structure"""
    entries = []

    # Pattern to match complete BibTeX entries
    pattern = r'(@\w+\s*\{[^@]*?\n\})'

    for match in re.finditer(pattern, content, re.DOTALL | re.IGNORECASE):
        start_pos = match.start()
        end_pos = match.end()
        entry_text = match.group(1)

        # Extract entry information
        entry_info = parse_single_entry(entry_text)
        if entry_info:
            entries.append({
                'start_pos': start_pos,
                'end_pos': end_pos,
                'original_text': entry_text,
                'parsed': entry_info
            })

    return entries


def parse_single_entry(entry_text):
    """Parse a single BibTeX entry to extract key fields"""
    try:
        # Extract entry type and key
        header_match = re.search(r'@(\w+)\s*\{\s*([^,\s]+)', entry_text, re.IGNORECASE)
        if not header_match:
            return None

        entry_type = header_match.group(1).lower()
        entry_key = header_match.group(2)

        # Extract fields
        fields = {}

        # Pattern to match field = {value} or field = "value"
        field_pattern = r'(\w+)\s*=\s*[{"]([^}]*)[}"]'

        for field_match in re.finditer(field_pattern, entry_text, re.DOTALL | re.IGNORECASE):
            field_name = field_match.group(1).lower()
            field_value = field_match.group(2).strip()
            fields[field_name] = field_value

        return {
            'ID': entry_key,
            'ENTRYTYPE': entry_type,
            **fields
        }

    except Exception as e:
        print(f"Error parsing entry: {e}")
        return None


def build_search_query(entry, query_type="flexible"):
    """Build PubMed search query from BibTeX entry"""

    if query_type == "title_only":
        if 'title' in entry:
            title = entry['title'].strip()
            if title:
                return f'{title}[Title]'
        return ""

    elif query_type == "title_author":
        query_parts = []

        if 'title' in entry:
            title = entry['title'].strip()
            if title:
                query_parts.append(f'{title}[Title]')

        if 'author' in entry:
            authors = entry['author'].split(' and ')
            if authors:
                first_author = authors[0].strip()
                if ',' in first_author:
                    last_name = first_author.split(',')[0].strip()
                else:
                    last_name = first_author.split()[-1]
                if last_name:
                    query_parts.append(f'{last_name}[Author]')

        return ' AND '.join(query_parts) if query_parts else ""

    else:  # "flexible" - default
        query_parts = []

        if 'title' in entry:
            title = entry['title'].strip()
            if title:
                query_parts.append(f'{title}[Title]')

        if 'author' in entry:
            authors = entry['author'].split(' and ')
            if authors:
                first_author = authors[0].strip()
                if ',' in first_author:
                    last_name = first_author.split(',')[0].strip()
                else:
                    last_name = first_author.split()[-1]
                if last_name:
                    query_parts.append(f'{last_name}[Author]')

        if len(query_parts) >= 2 and 'year' in entry:
            query_parts.append(f'{entry["year"]}[Publication Date]')

        return ' AND '.join(query_parts) if query_parts else ""


def search_pubmed(query, max_results=20):
    """Search PubMed using Entrez"""
    try:
        handle = Entrez.esearch(
            db="pubmed",
            term=query,
            retmax=max_results,
            sort="relevance"
        )
        search_results = Entrez.read(handle)
        handle.close()

        if not search_results['IdList']:
            return []

        handle = Entrez.efetch(
            db="pubmed",
            id=search_results['IdList'],
            retmode="xml"
        )
        articles = Entrez.read(handle)
        handle.close()

        return articles['PubmedArticle']

    except Exception as e:
        print(f"Error searching PubMed: {e}")
        return []


def extract_article_info(article):
    """Extract relevant information from PubMed article"""
    try:
        medline = article['MedlineCitation']
        pmid = medline['PMID']

        title = ""
        if 'ArticleTitle' in medline['Article']:
            title = str(medline['Article']['ArticleTitle'])

        authors = []
        if 'AuthorList' in medline['Article']:
            for author in medline['Article']['AuthorList']:
                if 'LastName' in author and 'ForeName' in author:
                    authors.append(f"{author['LastName']}, {author['ForeName']}")

        journal = ""
        if 'Journal' in medline['Article']:
            if 'Title' in medline['Article']['Journal']:
                journal = str(medline['Article']['Journal']['Title'])

        year = ""
        if 'DateCompleted' in medline:
            year = medline['DateCompleted']['Year']
        elif 'PubDate' in medline['Article']['Journal']['JournalIssue']:
            pub_date = medline['Article']['Journal']['JournalIssue']['PubDate']
            if 'Year' in pub_date:
                year = pub_date['Year']

        # Extract PMC ID if available
        pmc_id = ""
        if 'OtherID' in medline:
            for other_id in medline['OtherID']:
                if str(other_id).startswith('PMC'):
                    pmc_id = str(other_id)
                    break

        if not pmc_id and 'PubmedData' in article:
            if 'ArticleIdList' in article['PubmedData']:
                for article_id in article['PubmedData']['ArticleIdList']:
                    if hasattr(article_id, 'attributes') and article_id.attributes.get('IdType') == 'pmc':
                        pmc_id = str(article_id)
                        break

        return {
            'pmid': str(pmid),
            'pmc_id': pmc_id,
            'title': title,
            'authors': authors,
            'journal': journal,
            'year': year
        }

    except Exception as e:
        print(f"Error extracting article info: {e}")
        return None


def calculate_similarity(entry, pubmed_article):
    """Calculate similarity between BibTeX entry and PubMed article"""
    score = 0.0
    total_weight = 0.0

    title_weight = 0.7
    if 'title' in entry and pubmed_article['title']:
        title1 = clean_text(entry['title'])
        title2 = clean_text(pubmed_article['title'])
        title_sim = SequenceMatcher(None, title1, title2).ratio()
        score += title_sim * title_weight
        total_weight += title_weight
        print(f"      Title similarity: {title_sim:.3f}")

    author_weight = 0.25
    if 'author' in entry and pubmed_article['authors']:
        entry_authors = [clean_text(author.split(',')[0]) for author in entry['author'].split(' and ')]
        pubmed_authors = [clean_text(author.split(',')[0]) for author in pubmed_article['authors']]

        author_matches = 0
        for entry_author in entry_authors[:3]:
            for pubmed_author in pubmed_authors[:3]:
                if SequenceMatcher(None, entry_author, pubmed_author).ratio() > 0.7:
                    author_matches += 1
                    break

        if entry_authors:
            author_sim = author_matches / min(len(entry_authors), 3)
            score += author_sim * author_weight
            total_weight += author_weight
            print(f"      Author similarity: {author_sim:.3f} ({author_matches} matches)")

    year_weight = 0.05
    if 'year' in entry and pubmed_article['year']:
        if entry['year'] == pubmed_article['year']:
            score += year_weight
            print(f"      Year match: ✓")
        total_weight += year_weight

    if total_weight > 0:
        normalized_score = score / total_weight
    else:
        normalized_score = 0.0

    return normalized_score


def find_pmid_for_entry(entry, similarity_threshold=0.5):
    """Find PMID for a single BibTeX entry using multiple query strategies"""

    entry_id = entry.get('ID', 'Unknown')
    print(f"Searching for: {entry_id}")

    strategies = [
        ("title_author", "Title + Author"),
        ("flexible", "Flexible"),
        ("title_only", "Title Only")
    ]

    for strategy, description in strategies:
        query = build_search_query(entry, strategy)

        if not query:
            continue

        print(f"  Trying {description} strategy")
        print(f"  Query: {query}")

        articles = search_pubmed(query, max_results=20)

        if not articles:
            print(f"  No results for {description} strategy")
            continue

        best_match = None
        best_score = 0.0

        for article in articles:
            article_info = extract_article_info(article)
            if article_info:
                similarity = calculate_similarity(entry, article_info)
                print(f"    PMID {article_info['pmid']}: similarity = {similarity:.3f}")

                if similarity > best_score and similarity >= similarity_threshold:
                    best_match = article_info
                    best_score = similarity

        if best_match:
            print(f"  ✓ Found match with {description}: PMID {best_match['pmid']}")
            if best_match['pmc_id']:
                print(f"    PMC ID: {best_match['pmc_id']}")
            print(f"    Similarity score: {best_score:.3f}")
            return best_match
        else:
            print(f"  No good match with {description} (threshold: {similarity_threshold})")

    print(f"  ✗ No match found with any strategy")
    return None


def add_note_to_entry(entry_text, pmid, pmc_id=None):
    """Add note field to a BibTeX entry while preserving its structure"""

    # Build note content
    note_parts = []
    if pmid:
        note_parts.append(f"PMID: {pmid}")
    if pmc_id:
        note_parts.append(f"PMCID: {pmc_id}")

    if not note_parts:
        return entry_text

    new_note_content = "; ".join(note_parts) + "."

    # Check if note field already exists
    note_pattern = r'(\s*note\s*=\s*[{"])(.*?)([}"])'
    note_match = re.search(note_pattern, entry_text, re.DOTALL | re.IGNORECASE)

    if note_match:
        # Existing note field - append to it
        existing_note = note_match.group(2).strip()
        if existing_note.endswith('.'):
            existing_note = existing_note[:-1]

        updated_note = f"{existing_note}; {new_note_content}"
        new_entry = entry_text[:note_match.start()] + \
                    note_match.group(1) + updated_note + note_match.group(3) + \
                    entry_text[note_match.end():]
        return new_entry
    else:
        # No existing note field - add new one
        # Find the position just before the closing brace
        closing_brace_pos = entry_text.rfind('}')
        if closing_brace_pos == -1:
            return entry_text

        # Check if we need to add a comma to the last field
        content_before_closing = entry_text[:closing_brace_pos].strip()
        needs_comma = not content_before_closing.endswith(',')

        # Find the last field to add comma if needed
        if needs_comma:
            # Add comma to the end of the last field line
            lines = entry_text[:closing_brace_pos].rstrip().split('\n')
            if lines:
                lines[-1] = lines[-1] + ','
                modified_content = '\n'.join(lines) + '\n'
            else:
                modified_content = entry_text[:closing_brace_pos]
        else:
            modified_content = entry_text[:closing_brace_pos]

        # Insert the note field with proper indentation
        indent = "  "  # Use 2 spaces for indentation
        note_field = f"{indent}note={{{new_note_content}}}"

        new_entry = modified_content + note_field + "\n" + entry_text[closing_brace_pos:]
        return new_entry


def has_pubmed_ids_in_note(entry_text):
    """Check if entry already has PubMed IDs in note field"""
    note_pattern = r'note\s*=\s*[{"]([^}]*)[}"]'
    note_match = re.search(note_pattern, entry_text, re.IGNORECASE | re.DOTALL)

    if note_match:
        note_content = note_match.group(1).lower()
        return 'pmid:' in note_content or 'pmcid:' in note_content

    return False


def process_bibtex_file_preserve_structure(input_file, output_file, similarity_threshold=0.5, delay=1):
    """Process BibTeX file while preserving original structure"""

    # Read original file
    with open(input_file, 'r', encoding='utf-8') as f:
        original_content = f.read()

    print(f"Processing {input_file} while preserving structure...")
    print(f"Using similarity threshold: {similarity_threshold}")
    print("Search strategies: Title+Author → Flexible → Title Only\n")

    # Extract entries while preserving positions
    entries = extract_bibtex_entries(original_content)
    print(f"Found {len(entries)} BibTeX entries")

    # Process entries in reverse order (to maintain positions when modifying)
    matched_count = 0
    modified_content = original_content

    for i, entry_data in enumerate(reversed(entries), 1):
        entry_num = len(entries) - i + 1
        print(f"\nProcessing entry {entry_num}/{len(entries)}")

        # Skip if already has PubMed IDs
        if has_pubmed_ids_in_note(entry_data['original_text']):
            print(f"  Entry {entry_data['parsed'].get('ID', 'Unknown')} already has PubMed IDs in note")
            continue

        # Find PMID and PMC ID
        match_result = find_pmid_for_entry(entry_data['parsed'], similarity_threshold)

        if match_result:
            # Modify this entry
            new_entry_text = add_note_to_entry(
                entry_data['original_text'],
                match_result['pmid'],
                match_result['pmc_id']
            )

            # Replace in content
            modified_content = (
                    modified_content[:entry_data['start_pos']] +
                    new_entry_text +
                    modified_content[entry_data['end_pos']:]
            )

            matched_count += 1

        # Rate limiting
        time.sleep(delay)

    # Write enhanced file
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(modified_content)

    print(f"\n✓ Processing complete!")
    print(f"✓ Matched {matched_count}/{len(entries)} entries with PubMed/PMC IDs")
    print(f"✓ Structure-preserved BibTeX saved to: {output_file}")
    print(f"✓ All comments, formatting, and order preserved!")


def main():
    """Main function"""
    parser = argparse.ArgumentParser(description='Match BibTeX citations with PubMed IDs (preserving structure)')
    parser.add_argument('--email', '-e', help='Your email address for NCBI Entrez')
    parser.add_argument('--input', '-i', default='input.bib', help='Input BibTeX file')
    parser.add_argument('--output', '-o', default='output_with_pmids_preserved.bib', help='Output BibTeX file')
    parser.add_argument('--threshold', '-t', type=float, default=0.5, help='Similarity threshold (0.0-1.0)')
    parser.add_argument('--delay', '-d', type=float, default=1.0, help='Delay between requests (seconds)')

    args = parser.parse_args()

    # Handle email setting
    if args.email:
        Entrez.email = args.email
    elif Entrez.email == "your_email@example.com" or not Entrez.email or "@" not in Entrez.email:
        email = input("Please enter your email address for NCBI Entrez: ").strip()
        if not email or "@" not in email:
            print("Valid email address is required to use NCBI Entrez!")
            return
        Entrez.email = email

    print(f"Using email: {Entrez.email}")

    try:
        process_bibtex_file_preserve_structure(args.input, args.output, args.threshold, args.delay)
    except FileNotFoundError:
        print(f"Error: Could not find input file '{args.input}'")
        print("Please make sure the file exists or specify the correct path with --input")
    except Exception as e:
        print(f"An error occurred: {e}")


if __name__ == "__main__":
    main()