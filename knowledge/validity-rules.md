# Validity and consistency rules

The checker gets the extracted fields of a document and the field `today`, which is the date of the check. All examples and test data are synthetic.

## Passport

A passport is valid when its expiry date (`valid_until`) is after `today`. A passport whose expiry date is before `today` has expired and is rejected.

## Language certificate

A language certificate is valid for two years from its date of issue. A certificate that was issued more than two years before `today` is too old and is rejected.

## Degree certificate and transcript

A degree certificate or a transcript must show the name of the person, the name of the institution and the date of issue. If one of these three is missing, the document needs review.

## Grades

A grade must lie between the best grade and the lowest passing grade of the scale that is printed on the document. A grade outside this scale is inconsistent and the document needs review.

## Dates and contradictions

Dates must be in a logical order. A date of issue cannot be after `today`, and an issue date cannot be after the expiry date. A document that contradicts itself needs review. Examples are two different names, two different issue dates, two different levels, or a top grade that is marked as failed.

## Curriculum vitae

A curriculum vitae must show the name of the person and at least one entry with a date. If the name or every date is missing, the document needs review.