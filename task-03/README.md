# Task 03 — PDF passage cleanup

A conservative, dependency-free post-processor for the baseline JSONL from
[RAGUnderPressure Task 03](https://github.com/opencodeiiita/RAGUnderPressure/issues/106).

## Three cleanup steps

1. **Repeated page furniture:** detects lines recurring in the first/last three
   non-empty lines across multiple passages and removes only those lines at
   page edges. This avoids deleting a matching phrase from the body.
2. **Broken hyphenation:** joins alphabetic words split by a line-end hyphen
   (for example, the two lines `photo-` and `synthesis` become `photosynthesis`).
3. **Visual line wraps:** joins wrapped text while retaining blank-line paragraph
   boundaries, headings, sentence endings, and list starts.

The code keeps `passage_id`, `document_id`, `physical_page_number`, and
`source_page_ids` unchanged. It does not perform OCR and cannot reconstruct
reading order in complex multi-column pages.

## Setup and reproduction

Use Python 3.12.10 and the upstream Starter Pack setup. Keep the 32 PDFs and
all generated JSONL files local; do not commit them.

The dataset is stored beside this repository at
`C:\\Users\\HP\\Downloads\\NCERT_RAG_DATA`. From the RAGUnderPressure
project root, pass its relative path explicitly:

```powershell
python scripts/extract_pages.py --dataset-root ..\\NCERT_RAG_DATA --document-id kebo108 --output generated/task03-chapter.jsonl
python scripts/extract_pages.py --dataset-root ..\\NCERT_RAG_DATA --output generated/task03-baseline.jsonl
python scripts/validate_retrieval.py --passages generated/task03-baseline.jsonl
python scripts/clean_passages.py --input generated/task03-baseline.jsonl --output generated/task03-improved.jsonl
python scripts/validate_retrieval.py --passages generated/task03-improved.jsonl
python -m unittest discover -s tests -p "test_clean_passages.py" -v
```

## Verification still required on the real corpus

Run against the actual downloaded PDFs. Inspect the baseline and improved
versions of at least two passages side-by-side with their source pages. Confirm
that each removed repeated line is genuinely page furniture, that hyphenated
words are correct, and that joined lines preserve sentence order. Record real
passage IDs and official Page IDs in the Task 03 report. The structural
validator does not prove semantic fidelity.
