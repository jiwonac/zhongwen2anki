import argparse
from argparse import ArgumentError
from pathlib import Path
import re

from deep_translator import GoogleTranslator
import pandas as pd


ALLOWED_EXTENSIONS = ('.txt', '.tsv', '.csv')


def parse_args() -> argparse.Namespace:
    parser: argparse.ArgumentParser = argparse.ArgumentParser(description='A simple utility to clean up Chinese vocabulary TSV files produced from the Zhongwen browser extension for importing to Anki.')

    parser.add_argument(
        '--file', '-f',
        type=str,
        required=True,
        help='Target text file name or the folder in which to scan for "Zhongwen-Words*.txt" files.'
    )
    parser.add_argument(
        '--hanzi-type', '-t',
        type=str,
        default='simplified',
        choices=['simplified', 'traditional'],
        nargs='+',
        help='Whether to retain Simplified Chinese characters, Traditional Chinese characters, or both.'
    )
    parser.add_argument(
        '--silhouette', '-s',
        help='Whether to create a column for the silhouette of the word.',
        action='store_true'
    )
    parser.add_argument(
        '--def-separator', '-d',
        type=str,
        default=';',
        help='Separator symbol to separate multiple definitions.'
    )
    parser.add_argument(
        '--additional-languages', '-l',
        type=str,
        nargs='*',
        required=False,
        help='Additional languages codes to generate translated definitions for.'
    )
    parser.add_argument(
        '--remove-subwords', '-r',
        default=True,
        help='Whether to remove duplicate subwords from the word list.',
        action='store_true'
    )

    args: argparse.Namespace = parser.parse_args()
    return args


def get_files_to_process(file_arg: str) -> list[tuple[str, str]]:
    if file_arg.endswith(ALLOWED_EXTENSIONS):  # A filename is specified
        filepaths: list[Path] = [Path(file_arg)]
    else:  # A folder is specified
        folder: Path = Path(file_arg)

        # Sanity check the folder path
        if not folder.exists():
            raise FileNotFoundError(f"Path does not exist: {folder}")
        if not folder.is_dir():
            raise NotADirectoryError(f"Path is not a directory: {folder}")

        # Get files matching pattern 'Zhongwen-words*[ALLOWED_EXTENSIONS]'
        filepaths: list[Path] = [f for ext in ALLOWED_EXTENSIONS for f in Path(folder).glob(f'Zhongwen-Words*{ext}')]
        print(filepaths)

    ret: list[tuple[str, str]] = []
    for filepath in filepaths:
        match = re.match(r'Zhongwen-Words(.*)\.(tsv|txt|csv)$', str(filepath))
        if match:
            middle_part: str = match.group(1)  # The part caught by *
        else:
            middle_part: str = ''

        output_filename: str = f'Anki-Words{middle_part}.csv'
        output_path: Path = filepath.parent / output_filename

        ret.append((str(filepath), str(output_path)))

    return ret


def add_translations(row, additional_languages: list[str], separator: str):
    # Get the chinese word
    chinese_word: str = row.get('simplified') or row.get('traditional')
    if not chinese_word or pd.isna(chinese_word):
        return row['definition']

    # Start with the existing definition
    definition = row['definition']

    # Add translations for each language
    for lang_code in additional_languages:
        try:
            translator = GoogleTranslator(source='zh-CN', target=lang_code)
            translation = translator.translate(chinese_word)
            definition += f"{separator} {translation}"
        except Exception as e:
            print(f"Translation failed for {chinese_word} to {lang_code}: {e}")

    return definition


def process_single_file(filename: str, hanzi_type: list[str], silhouette: bool, def_separator: str,
                        additional_languages: list[str], remove_subwords: bool) -> pd.DataFrame:
    # Sanity check arguments
    file_path = Path(filename)
    if (not file_path.exists()) or (not file_path.is_file()):
        raise FileNotFoundError(f"File does not exist: {file_path}")
    if not hanzi_type:
        raise ArgumentError(f"Argument hanzi_type must have at least one of the following values: traditional, simplified, but got {hanzi_type}.")

    # Import file as dataframe
    df: pd.DataFrame = pd.read_csv(file_path, sep='\t', header=None, skip_blank_lines=True, index_col=False,
                                   names=['simplified', 'traditional', 'pinyin', 'definition'])
    df = df.dropna(axis=1, how='all')  # Drop any completely empty columns

    # Drop simplified or traditional if not wanted
    if 'simplified' not in hanzi_type:
        df = df.drop('simplified', axis=1)
    if 'traditional' not in hanzi_type:
        df = df.drop('traditional', axis=1)
    chinese_col: str = 'traditional' if 'traditional' in df.columns else 'simplified'

    # Calculate word length for silhouette and subword removal
    df['length'] = df['traditional'].str.len() if 'traditional' in df.columns else df['simplified'].str.len()

    # Create the silhouette column if wanted
    if silhouette:
        df['silhouette'] = df['length'].apply(lambda x: ' '.join(['_'] * x))

    # Replace existing definition separators
    df['definition'] = df['definition'].str.replace(' ◆', def_separator, regex=False)

    # Remove subwords if wanted
    if remove_subwords:
        all_words = set(df[chinese_col].dropna())

        def is_subword_prefix(word: str):
            if len(word) != 1:
                return False
            for other_word in all_words:
                if len(other_word) > 1 and other_word.startswith(word):
                    return True
            return False

        df = df[~df[chinese_col].apply(lambda x: is_subword_prefix(x))]

    # Add additional language definitions
    df['definition'] = df.apply(
        lambda row: add_translations(row, additional_languages, separator=def_separator),
        axis=1
    )

    # Drop 'length' column now that it's not needed
    df = df.drop('length', axis=1)

    return df


def main():
    args = parse_args()

    # Find Zhongwen export files to process
    files_to_process: list[tuple[str,str]] = get_files_to_process(args.file)
    print(f"Found files to process: {files_to_process}")

    # Process each file separately and store result
    for file in files_to_process:
        processed_df: pd.DataFrame = process_single_file(file[0], args.hanzi_type, args.silhouette, args.def_separator,
                                                         args.additional_languages, args.remove_subwords)
        processed_df.to_csv(file[1], index=False)

if __name__ == '__main__':
    main()
