# Authored lesson content

Store one JSON object per canonical KC in this directory. Files are validated by
`app.content.lessons.load_lessons()` against schema version `1.0` and the
canonical KC IDs from `backend/content/graph.json`.

The schema supports explanation, worked-example, misconception, callout and
visualization-brief sections. Use plain text and structured fields; raw HTML,
executable markup and assessment answer keys are not allowed.

A lesson remains `draft` until it has been genuinely reviewed. Set
`review_status` to `peer_reviewed`, provide the real `reviewed_by` identity, and
set `publication_status` to `published` only after that review has occurred.
AI inspection or internal automated checks are not external peer review.

Known KCs without published content are returned by the API as
`status: unpublished`; no placeholder lesson is fabricated.
