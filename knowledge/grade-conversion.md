# Grade conversion to the German scale

Applicants bring grades from many systems. The checker converts a grade to the German scale (1.0 is best, 4.0 is the lowest pass) with the modified Bavarian formula.

## Formula

    x = 1 + 3 * (Nmax - Nd) / (Nmax - Nmin)

- `x` is the German grade
- `Nmax` is the best possible grade in the original system
- `Nmin` is the lowest passing grade in the original system
- `Nd` is the grade the applicant achieved

## Examples (synthetic)

Percentage system with 100 as best and 50 as lowest pass:

| Achieved | Calculation | German grade |
| --- | --- | --- |
| 75 | 1 + 3 * (100 - 75) / (100 - 50) | 2.5 |
| 85 | 1 + 3 * (100 - 85) / (100 - 50) | 1.9 |
| 60 | 1 + 3 * (100 - 60) / (100 - 50) | 3.4 |

## Notes for the checker

- A grade below the lowest passing grade is not converted. The case goes to a reviewer.
- The source of every converted grade is this document, so the reviewer can see the formula and the inputs.