#!/usr/bin/env bash
# Print the filled-in schedule HTML to a one-page PDF, check the page count,
# and save a PNG preview next to it.
#
# Usage: print_pdf.sh <schedule.html> [out.pdf]
#   out.pdf defaults to the HTML path with .pdf instead of .html.
#
# Uses Chrome/Chromium headless if found, else weasyprint. The page check and
# preview need poppler-utils (pdfinfo, pdftoppm); without them they're skipped
# with a note. Exit status: 0 on one page, 3 if the PDF runs past one page,
# 1 on other errors.
set -euo pipefail

[ $# -ge 1 ] && [ $# -le 2 ] || { sed -n '2,11p' "$0"; exit 1; }
html=$1
[ -f "$html" ] || { echo "No such file: $html" >&2; exit 1; }
html_abs=$(cd "$(dirname "$html")" && pwd)/$(basename "$html")
pdf=${2:-${html%.html}.pdf}
case $pdf in /*) ;; *) pdf=$PWD/$pdf ;; esac
mkdir -p "$(dirname "$pdf")"

chrome=""
for c in google-chrome-stable google-chrome chromium chromium-browser chrome \
         "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
         "/Applications/Chromium.app/Contents/MacOS/Chromium"; do
  if command -v "$c" >/dev/null 2>&1 || [ -x "$c" ]; then chrome=$c; break; fi
done

if [ -n "$chrome" ]; then
  profile=$(mktemp -d)
  trap 'rm -rf "$profile"' EXIT
  "$chrome" --headless=new --disable-gpu --no-pdf-header-footer \
    --user-data-dir="$profile" --print-to-pdf="$pdf" "file://$html_abs" \
    >/dev/null 2>&1
elif command -v weasyprint >/dev/null 2>&1; then
  weasyprint "$html_abs" "$pdf"
else
  echo "Need Chrome/Chromium or weasyprint to print." >&2; exit 1
fi
[ -s "$pdf" ] || { echo "Printing produced no PDF." >&2; exit 1; }
echo "PDF: $pdf"

if command -v pdfinfo >/dev/null 2>&1; then
  pages=$(pdfinfo "$pdf" | awk '/^Pages:/ {print $2}')
  echo "Pages: $pages"
else
  pages=""
  echo "Note: pdfinfo not found (poppler-utils); page count not checked."
fi

if command -v pdftoppm >/dev/null 2>&1; then
  pdftoppm -r 110 -png -singlefile -f 1 -l 1 "$pdf" "${pdf%.pdf}"
  echo "Preview: ${pdf%.pdf}.png"
else
  echo "Note: pdftoppm not found (poppler-utils); no preview written."
fi

if [ -n "$pages" ] && [ "$pages" -gt 1 ]; then
  echo "Runs to $pages pages. Shorten the 'why' text, then margins/type size, and reprint." >&2
  exit 3
fi
