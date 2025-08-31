#!/usr/bin/env python3
"""
Script to match BibTeX citations with PubMed IDs using Biopython
"""

import re
import time
import sys
import argparse
from Bio import Entrez
import bibtexparser
from bibtexparser.bparser import BibTexParser
from bibtexparser.bwriter import BibTexWriter
from difflib import SequenceMatcher

# Set your email for NCBI Entrez (required)
# You can either set it here directly or the script will prompt you
Entrez.email = "your_email@example.com"  # Replace with your actual email


def clean_text(text):
    """Clean text for better matching"""
    if not text:
        return ""
    # Remove special characters, extra spaces, convert to lowercase
    text = re.sub(r'[^\w\s]', ' ', text.lower())
    text = re.sub(r'\s+', ' ', text.strip())
    return text


def build_search_query(entry, query_type="flexible"):
    """Build PubMed search query from BibTeX entry"""

    if query_type == "title_only":
        # Most permissive: just title
        if 'title' in entry:
            title = entry['title'].strip()
            if title:
                return f'{title}[Title]'
        return ""

    elif query_type == "title_author":
        # Core approach: title + first author only
        query_parts = []

        # Add full title (no quotes!)
        if 'title' in entry:
            title = entry['title'].strip()
            if title:
                query_parts.append(f'{title}[Title]')

        # Add first author last name (no quotes!)
        if 'author' in entry:
            authors = entry['author'].split(' and ')
            if authors:
                first_author = authors[0].strip()
                # Extract last name
                if ',' in first_author:
                    last_name = first_author.split(',')[0].strip()
                else:
                    # Assume last word is last name
                    last_name = first_author.split()[-1]
                if last_name:
                    query_parts.append(f'{last_name}[Author]')

        return ' AND '.join(query_parts) if query_parts else ""

    else:  # "flexible" - default
        # Flexible approach: title + author + optional year
        query_parts = []

        # Full title is required (no quotes!)
        if 'title' in entry:
            title = entry['title'].strip()
            if title:
                query_parts.append(f'{title}[Title]')

        # First author (no quotes!)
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

        # Year as optional (only add if we have title + author)
        if len(query_parts) >= 2 and 'year' in entry:
            query_parts.append(f'{entry["year"]}[Publication Date]')

        return ' AND '.join(query_parts) if query_parts else ""


def search_pubmed(query, max_results=10):
    """Search PubMed using Entrez"""
    try:
        # Search for articles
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

        # Fetch article details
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

        # Extract title
        title = ""
        if 'ArticleTitle' in medline['Article']:
            title = str(medline['Article']['ArticleTitle'])

        # Extract authors
        authors = []
        if 'AuthorList' in medline['Article']:
            for author in medline['Article']['AuthorList']:
                if 'LastName' in author and 'ForeName' in author:
                    authors.append(f"{author['LastName']}, {author['ForeName']}")

        # Extract journal
        journal = ""
        if 'Journal' in medline['Article']:
            if 'Title' in medline['Article']['Journal']:
                journal = str(medline['Article']['Journal']['Title'])

        # Extract year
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

        # Also check in PubmedData for PMC ID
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

    # Title similarity (most important - weight 0.7)
    title_weight = 0.7
    if 'title' in entry and pubmed_article['title']:
        title1 = clean_text(entry['title'])
        title2 = clean_text(pubmed_article['title'])
        title_sim = SequenceMatcher(None, title1, title2).ratio()
        score += title_sim * title_weight
        total_weight += title_weight
        print(f"      Title similarity: {title_sim:.3f}")

    # Author similarity (weight 0.25)
    author_weight = 0.25
    if 'author' in entry and pubmed_article['authors']:
        entry_authors = [clean_text(author.split(',')[0]) for author in entry['author'].split(' and ')]
        pubmed_authors = [clean_text(author.split(',')[0]) for author in pubmed_article['authors']]

        author_matches = 0
        for entry_author in entry_authors[:3]:  # Check first 3 authors
            for pubmed_author in pubmed_authors[:3]:
                if SequenceMatcher(None, entry_author, pubmed_author).ratio() > 0.7:
                    author_matches += 1
                    break

        if entry_authors:
            author_sim = author_matches / min(len(entry_authors), 3)
            score += author_sim * author_weight
            total_weight += author_weight
            print(f"      Author similarity: {author_sim:.3f} ({author_matches} matches)")

    # Year similarity (weight 0.05) - optional
    year_weight = 0.05
    if 'year' in entry and pubmed_article['year']:
        if entry['year'] == pubmed_article['year']:
            score += year_weight
            print(f"      Year match: ✓")
        total_weight += year_weight

    # Normalize score by actual weights used (handles missing fields)
    if total_weight > 0:
        normalized_score = score / total_weight
    else:
        normalized_score = 0.0

    return normalized_score


def find_pmid_for_entry(entry, similarity_threshold=0.5):
    """Find PMID for a single BibTeX entry using multiple query strategies"""

    entry_id = entry.get('ID', 'Unknown')
    print(f"Searching for: {entry_id}")

    # Try different query strategies in order of preference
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

        articles = search_pubmed(query, max_results=20)  # Increased from 10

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


def process_bibtex_file(input_file, output_file, similarity_threshold=0.5, delay=1):
    """Process entire BibTeX file and add PMIDs"""

    # Parse BibTeX file
    parser = BibTexParser(common_strings=True)

    with open(input_file, 'r', encoding='utf-8') as f:
        bib_database = bibtexparser.load(f, parser=parser)

    print(f"Loaded {len(bib_database.entries)} entries from {input_file}")
    print(f"Using similarity threshold: {similarity_threshold}")
    print("Search strategies: Title+Author → Flexible → Title Only\n")

    # Process each entry
    matched_count = 0
    for i, entry in enumerate(bib_database.entries, 1):
        print(f"\nProcessing entry {i}/{len(bib_database.entries)}")

        # Skip if PMID already exists in note field
        existing_note = entry.get('note', '').lower()
        if 'pmid:' in existing_note or 'pmcid:' in existing_note:
            print(f"  Entry {entry.get('ID', 'Unknown')} already has PubMed IDs in note field")
            continue

        # Find PMID and PMC ID
        match_result = find_pmid_for_entry(entry, similarity_threshold)

        if match_result:
            # Build note content
            note_parts = []
            if match_result['pmid']:
                note_parts.append(f"PMID: {match_result['pmid']}")
            if match_result['pmc_id']:
                note_parts.append(f"PMCID: {match_result['pmc_id']}")

            if note_parts:
                new_note = "; ".join(note_parts) + "."

                # Handle existing note field
                if 'note' in entry and entry['note'].strip():
                    existing_note = entry['note'].strip()
                    # Remove trailing period if exists
                    if existing_note.endswith('.'):
                        existing_note = existing_note[:-1]
                    entry['note'] = f"{existing_note}; {new_note}"
                else:
                    entry['note'] = new_note

                matched_count += 1

        # Be nice to NCBI servers
        time.sleep(delay)

    # Write updated BibTeX file
    writer = BibTexWriter()
    writer.indent = '  '

    with open(output_file, 'w', encoding='utf-8') as f:
        bibtexparser.dump(bib_database, f, writer=writer)

    print(f"\n✓ Processing complete!")
    print(f"✓ Matched {matched_count}/{len(bib_database.entries)} entries with PubMed/PMC IDs")
    print(f"✓ Updated BibTeX saved to: {output_file}")


def main():
    """Main function"""
    parser = argparse.ArgumentParser(description='Match BibTeX citations with PubMed IDs')
    parser.add_argument('--email', '-e', help='Your email address for NCBI Entrez')
    parser.add_argument('--input', '-i', default='input.bib', help='Input BibTeX file')
    parser.add_argument('--output', '-o', default='output_with_pmids.bib', help='Output BibTeX file')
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
        process_bibtex_file(args.input, args.output, args.threshold, args.delay)
    except FileNotFoundError:
        print(f"Error: Could not find input file '{args.input}'")
        print("Please make sure the file exists or specify the correct path with --input")
    except Exception as e:
        print(f"An error occurred: {e}")


if __name__ == "__main__":
    main()