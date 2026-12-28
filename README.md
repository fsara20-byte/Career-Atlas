# Career Atlas

[Open Career Atlas](https://fsara20-byte.github.io/Career-Atlas/) for UAE vacancies, saved roles, applications, interview preparation and contacts.

## Working with the dashboard

- **Today** prioritises recent employer evidence, spring starts, summer programmes and relevant responsibilities. The next dates combine employer deadlines with private follow-ups. New · 15 days includes every captured, deduplicated role published or first detected within the last 15 Dubai calendar days, even if applied, hidden, restricted, or archived. Verified publication and first detection are separate; Applied opens the corresponding private application and notes.
- **Opportunities** has programme, discipline, location and eligibility filters. Top picks exclude restricted roles, applications already submitted, known mismatches and senior roles. The broader view includes other disciplines. Open the employer link to confirm all requirements, the deadline and whether the application is accepting submissions.
- **Eligibility** uses recorded criteria and an optional local profile. A possible match requires more checks. A manual positive review expires after seven days or a profile change. The application limit checks use local submissions, including closed ones, and cannot see an external candidate account.
- **Employers** separates firm tiers from the role’s actual discipline. View an employer for board status, source URLs, notes and next review dates. Each feed covers the relevant configured board. A verified feed can still miss a separate campus programme. Partial checks, failures, deferrals and unconfigured employers all require additional review.
- **Applications** supports manual entries, stage history, date reminders, notes and CV versions. Assessment and interview totals reflect recorded stage history. Existing entries in this browser use the same storage key as the earlier tracker.
- **Networking** and **Prep** keep private follow-ups and practice notes. **Events** opens the separate curated programme calendar.

## Privacy and recovery

The website and repository history are public. Never commit an application, CV, backup, personal identifier or contact record. Tracker data uses local browser storage without account sync. Other people with the same browser profile and scripts sharing this GitHub Pages origin may have access to local storage. Clearing the site's storage can erase it.

On the first visit with saved applications, an encrypted recovery copy is created in browser storage. Access it from **Applications → Back up**. It only contains application records and their local role details. Original records remain in the same browser storage. Clearing site data also removes the local recovery copy and its device key.

Use **Profile & data → Back up or restore** to download a password-protected file before changing devices or clearing data. The file includes CV text if saved, applications, notes, contacts, practice and events. Keep the password separately. Restore previews the file and merges missing records, preserving existing entries on conflicts. Older Career Watch v1 JSON files are supported and should be treated as sensitive plaintext. Standalone exports from the separate events calendar are also plaintext.

## Maintenance

The scheduled GitHub Actions workflow requests lightweight fast checks every five minutes for explicitly selected public boards, while broader priority and rotating boards retain the six-hour schedule. Fast runs publish only on material posting/health/cooldown changes. Unchanged runs can be checked in Actions history; the dashboard shows the last published evidence, not real-time exhaustive inventory. GitHub scheduling, employer rate limits and posting visibility prevent a same-minute guarantee. Role-first expansion adds verified careers sources in real estate, corporate development, sovereign investing, strategy and commercial finance. See `role-discovery.html`. Rate limits can defer requests. The coverage report records the most recent outcome per board. Review the source times and counts in the site footer. Scheduled runs can be delayed.

1. Maintain the employer directory in `data/companies.json` and approved sources in `config/sources.json`.
2. The collector in `scripts/update_jobs.py` handles platform feeds and uses `scripts/official_boards.py` for selected public listing pages. Incomplete scans cannot establish that a role closed.
3. The audit in `scripts/audit_coverage.py` generates `data/monitoring-coverage.json`. The static build embeds this report and the roles into `index.html`. Reload after a deployment.
4. Edit the template and files under `scripts/`, then run the commands below. Commit the generated site with source changes. The vacancy workflow builds and deploys Pages after each successful scan. The events workflow publishes the checked-in site directly when event data or the template changes.

```sh
python -m unittest discover -s tests -v
node --check scripts/app.js
node --check scripts/cv_match.js
python scripts/build_site.py
node tests/tracker.cjs
```

The tracker smoke test uses synthetic local state and executes the generated JavaScript without network calls. It checks the main view functions, stage updates, contact storage, eligibility, backup encryption and restoration. Check the deployed interface separately for browser behaviour.
