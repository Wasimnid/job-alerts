# Job Alerts: setup (Windows + iPhone, about 20 minutes)

You need: a free GitHub account, a free OpenWeb Ninja account, iPhone on iOS 16.4 or later.

## 1. Get a job search key
1. Sign up at https://www.openwebninja.com/api/jsearch and subscribe to the **free** JSearch plan.
2. Copy your API key. The free plan allows 200 requests a month; this app uses about 5 a day.

## 2. Put the files on GitHub
1. Unzip this folder on your PC.
2. On https://github.com create a new **public** repository called `job-alerts`.
3. Click "uploading an existing file", drag in **everything inside** the job-alerts folder
   (including the `.github` folder), then **Commit changes**.
4. Check that `.github/workflows/jobs.yml` is listed. If it is missing, use
   Add file > Create new file, type that exact path, and paste the file's contents.

## 3. Switch it on
1. Repository **Settings > Pages > Source: GitHub Actions**.
2. **Settings > Secrets and variables > Actions > New repository secret**
   Name `JSEARCH_API_KEY`, value: your key.
3. **Actions** tab > Job alerts > **Run workflow**. Wait for the green tick.
   Your app is at `https://YOUR-USERNAME.github.io/job-alerts/`

## 4. Install on your iPhone
1. Open that address in Safari > Share > **Add to Home Screen** (leave "Open as Web App" on if shown).
2. Open the new **Job Alerts** icon > Notification setup > **Turn on notifications** > Allow.
3. Tap **Copy setup code**. Add it as a second GitHub secret named `PUSH_CONFIG`
   (sign in to GitHub on the iPhone, or send the code to yourself privately).

## 5. Test the notification
A notification is sent only when there are **new** jobs, and your first run already recorded them.
To test now: open `seen.json` in the repository, edit it to contain just `[]`, commit,
then Actions > Job alerts > Run workflow. (You may see some jobs listed twice after this test.)

## Daily use
Jobs are checked every day around 08:17 UAE time (GitHub can run late).
Tap a job to open its application page.

## Changing the search
Edit `SEARCHES` and `TITLE_FILTER` at the top of `check_jobs.py`.
Each search term costs one request per run, so 6 terms a day is the free limit.

## Privacy
The repository and app page are public: anyone with the address can see the job list and search terms.
Your API key and setup code stay private as secrets. Do not put your name, CV or salary in the files.

## If something fails
- Red run in Actions: open it and read the failed step.
- "All searches failed": wrong key or monthly quota used up.
- Notification step fails with 404/410: redo step 4.2 and update `PUSH_CONFIG`.
- GitHub may pause schedules in inactive repositories; re-enable it in the Actions tab.
