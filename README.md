# OPT Career Intelligence Agent

> **SE 511 rebuild (December 2026).** The [`rebuild/`](rebuild/) folder holds OPT Career Intelligence Agent 2.0: a tested, grounded rebuild of this app's sponsorship lookup, with requirements, design records, UML, an accuracy evaluation on the full USCIS file, and 68 automated tests. It started with an audit of this prototype, which found two data bugs that are now fixed here too (see "Audit and fixes" below).

A job search assistant for international students on F-1 OPT and STEM OPT. It finds openings for your role and city, then checks each employer against the U.S. government's record of H-1B petitions, so you can see which companies have actually sponsored visas before you apply.

Live app: https://opt-career-intelligence-agent.streamlit.app/

## Why I built it

Most students on OPT apply to companies that have never sponsored a visa, because nothing on a job posting tells them. That made my own search much harder than it needed to be. The information is public, in USCIS filings, but not in a form anyone can use while applying to dozens of jobs.

## What it does

You enter your visa status, skills, experience, target role and city, and can upload your resume. The agent then:

1. searches live job postings for that role and city,
2. looks up each employer's H-1B petition history in the USCIS data,
3. scores each job against your profile,
4. returns a table that ranks the jobs by fit and sponsorship record, with a short strategy for your situation.

## How it works

The model (openai/gpt-oss-120b, served by Groq) decides which tools to call and when. It has three:

- `search_jobs(role, city)` searches live postings through the Tavily API.
- `check_sponsorship(company_name)` looks the employer up in the USCIS H-1B Employer Data Hub file for FY2026 (36,631 employers, included in this repo) and returns its approvals, denials and approval rate.
- `analyze_resume()` reads the uploaded PDF with pypdf so the advice fits the person.

The answers come from three places the model could not know on its own: the live postings, the USCIS data, and the student's own profile and resume. The app runs on Streamlit Community Cloud.

## Prompts

The first prompt only asked for matching jobs, and sponsorship never came up. The second added sponsorship and the student's profile, but the agent often skipped the sponsorship lookup and guessed. The final version requires a lookup for every company it finds and a fixed table format, so every rating comes from the data.

## Testing

`evaluation/eval_real.py` checks `check_sponsorship` against 10 companies whose sponsorship record is known. It gets 8 of 10 right. Amazon (6,536 approvals across its legal entities), Microsoft (2,273) and Deloitte (1,359) are rated correctly. The two misses show real limits of looking companies up by name:

- "Dice" now matches only DICE IT SOLUTIONS (8 approvals), an IT firm that is not the Dice job board. A name search cannot tell two companies with similar names apart, which is why the rebuild asks the user to choose.
- Coca-Cola files under several legal entity names, so a search on the brand name finds only part of its record.

## Audit and fixes (December 2026)

Auditing this prototype on the real file for the SE 511 rebuild found two data bugs, both fixed in `tools.py`:

- USCIS writes counts over 999 with a comma ("1,323"), and the lookup read those as zero. That dropped 9,501 petition decisions from six large sponsors; Apple Inc showed 1,059 approvals instead of 2,381.
- Names were matched by substring, so "Meta" also counted metal companies and "GE" counted 2,493 rows. Lookups now match whole words.

The full defect log is in [`rebuild/docs/defect_log.md`](rebuild/docs/defect_log.md).

(`evaluation/results.json` holds the score from an earlier test against a hand-made list, which this file replaced.)

Before release I also checked the agent's answers against the source data. In some cases it gave confident advice that would have been unsafe for a student's visa status, so I added rules to the prompt to stop that before anyone used it.

## What changed from my first draft

My first version of `check_sponsorship` was a hard-coded list of 11 companies. My instructor pointed out that it was a mock, so I replaced it with the USCIS data, rewrote the evaluation, moved from OpenAI to Groq, added the comparison table and added retries for rate limits. BUILD_LOG.md has the full history.

Groq retired the Llama 3.3 70B model the app first used in August 2026, so in December 2026 I moved the app to openai/gpt-oss-120b.

## Limits

- Sponsorship ratings are only as good as the employer names in the search results. Job boards such as Dice and OPTnation post for other companies.
- Companies that file under a different legal name can be missed.
- The USCIS file is a quarterly snapshot, so it shows sponsorship history, not this week's hiring.

## Run it yourself

1. Clone this repo.
2. `pip install -r requirements.txt`
3. Create `.streamlit/secrets.toml` with your own keys:

   ```
   GROQ_API_KEY = "your-key"
   TAVILY_API_KEY = "your-key"
   ```

4. `streamlit run app.py`

## Example

For a Data Analyst role in New York on F-1 STEM OPT, the agent found live postings, checked each employer, and rated Capital One (534 H-1B approvals, 99.3% approval rate) as a company to apply to now, while job-board listings with no petition history were rated as ones to skip.

Cynthia Mutua
