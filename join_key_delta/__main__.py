import argparse
import csv
import json
import sys

from .audit import audit_csv
from .report import render


def main(argv=None):
    parser = argparse.ArgumentParser(description='Compare CSV inner-join key refinement without materializing pairs.')
    parser.add_argument('left')
    parser.add_argument('right')
    parser.add_argument('--base', nargs=2, action='append', required=True, metavar=('LEFT', 'RIGHT'))
    parser.add_argument('--add', nargs=2, action='append', required=True, metavar=('LEFT', 'RIGHT'))
    parser.add_argument('--top', type=int, default=5)
    parser.add_argument('--max-stranded-left', type=int)
    parser.add_argument('--format', choices=('text', 'json'), default='text')
    args = parser.parse_args(argv)
    try:
        report = audit_csv(args.left, args.right, base=args.base, added=args.add, top=args.top,
                           max_stranded_left=args.max_stranded_left)
    except (ValueError, OSError, csv.Error) as error:
        # Avoid echoing paths, headers or field contents from parser/OS exceptions.
        if isinstance(error, UnicodeError): message = 'input is not valid UTF-8'
        elif isinstance(error, OSError): message = 'unable to read an input CSV file'
        elif isinstance(error, csv.Error): message = 'CSV syntax or parser field limit error'
        else: message = str(error)
        print('error: ' + message, file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=True, indent=2) if args.format == 'json' else render(report), end='\n' if args.format == 'json' else '')
    return 1 if report['guard']['exceeded'] else 0


if __name__ == '__main__':
    sys.exit(main())
