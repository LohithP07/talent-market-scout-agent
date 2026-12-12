# Talent Market Brief — Software Engineer in Austin, Texas

*As of 2026-12-12 07:35:29 UTC · Source: Adzuna · US*

## Summary

Demand for Software Engineer (Java/Angular) is competitive: 55 relevant postings from 35 employers, with a median age of 6.5 days. Disclosed pay has a median of $165k (IQR $143k – $192k) from 17 postings; only 31% of ads disclose pay, so treat the band as directional. The most requested skills are Java, Angular and SQL; lead the job description with them. Caveat: skill shares cover the 47% of postings with usable evidence; only 36% of postings name the target location, so demand is an upper bound.

## Market snapshot

| Metric | Value |
|---|---:|
| Ads reported for the primary query | 83 |
| Postings fetched | 83 |
| Relevant postings analysed | 55 |
| Duplicates removed | 7 |
| Distinct employers | 35 |
| Median posting age | 6.5 days |
| Posted in last 14 days | 75% |
| Remote-friendly | 18% |
| Location match | 36% |

**Top employers/recruiters:** Charles Schwab (7), Capital One (4), Oracle (3), Deloitte (3), Insight Global (3)

## Compensation

| Metric | Value |
|---|---:|
| Median | $165k |
| Middle 50% | $143k – $192k |
| Postings with disclosed pay | 17 |
| Pay disclosure rate | 31% |
| Predicted-salary share | 69% |

Predicted salaries are excluded from the median. 31% disclosure means the band is directional.

## Most requested skills

| Skill | Postings | Share |
|---|---:|---:|
| Java | 12 | 46% |
| Angular | 6 | 23% |
| SQL | 4 | 15% |
| TypeScript | 4 | 15% |
| React | 4 | 15% |
| .NET | 4 | 15% |
| Microservices | 4 | 15% |
| Python | 3 | 12% |
| Oracle | 3 | 12% |
| Spring | 3 | 12% |

Shares cover the 47% of analysed postings that yielded skill evidence. Adzuna truncates descriptions, so missing text is not proof a skill was absent.

## Insights

- **[Low · n=55]** **55** relevant postings were analysed from **83** fetched; Adzuna reports **83** matching ads for the primary query, after **7** duplicates were removed.
- **[Low · n=55]** Only **36%** of analysed postings explicitly name the target location; the rest may be nearby, remote or mislabelled. Treat the demand count as an upper bound on the local market.
- **[Low · n=55]** **75%** of relevant postings were created in the last 14 days; the median age is **6.5** days.
- **[High · n=55]** **35** distinct employers are hiring; the top employers are Charles Schwab (7), Capital One (4), Oracle (3). The top 5 account for **36%** of postings.
- **[Medium · n=17]** Median disclosed salary is **$165k** (IQR **$143k – $192k**) from **17** postings.
- **[High · n=55]** **31%** of relevant postings disclose pay; **69%** carry Adzuna-predicted salaries, which are excluded from the median.
- **[Medium · n=26]** The most requested skills are **Java** (46%), **Angular** (23%), **SQL** (15%).

## Recommendations

- **Suggested title:** Software Engineer (Java/Angular)
- **Salary band:** $143k – $192k
- **Lead with:** Java, Angular, SQL, TypeScript, React
- **Title variants to test:** Software Engineer, Software Developer, Full Stack Engineer, Back End Developer, Front End Developer, Application Engineer
- Title reflects the primary search wording; the band is the middle 50% of disclosed salaries; the skills are the most frequently requested technical skills.

## Hiring outlook

**Competitive** — The market is competitive, supported by 35 active employers hiring for this role.

## Run notes

**Questions asked and answers:**
- Which kind of engineer is this? → **Software engineer**
- How broad should the Texas search be? → **Austin metro**
- Postings fetched: 83; analysed: 55; duplicates removed: 7.
- Broadening attempts: 0; API calls: 6; cache hits: 3.
**Assumptions:**
- Seniority was not specified; assumed mid-level.
- Currency was inferred from the target country.
- Structured Adzuna salaries are treated as annual values; values below 500 are treated as hourly and annualised at 2,080 hours/year.
- Salaries parsed from descriptions are annualised (hourly x 2,080, monthly x 12, weekly x 52).
- Predicted salaries are excluded from the median and reported separately.
- Only 47% of postings yielded skill evidence; Adzuna truncates descriptions, so skill shares cover those postings only.
- Only 36% of postings match the target location string; the market scope may be wider.

## Method

- Source: Adzuna API, retrieved 2026-12-12T07:35:29 UTC.
- Window: postings up to 30 days old; query variants: Software Engineer, Software Developer, Full Stack Engineer, Back End Developer, Front End Developer, Application Engineer
- Dedupe: exact id, company+title+location fingerprint, and 5-gram description similarity (Jaccard >= 0.85).
- Salary: disclosed structured values plus salary strings parsed from descriptions; predicted salaries excluded; annualised to the local currency.
- Confidence: computed from evidence count, consistency and data quality (see app/analysis/confidence.py).
- Relevance: title-family matching plus description terms; excluded postings are reported in run notes.

---
*Generated by Talent Market Scout Agent · Jobs data by Adzuna · Confidence tags are heuristic, not statistical guarantees.*
