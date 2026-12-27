# Collecting student data for the poster graphs (build 1.9.7)

This round tests everything except the breathing trials: the anatomy assembly (5 single pieces, then the full build), the 3 graph questions on the sample heart-rate graph, the 2 reading passages, and the usability questionnaire (SUS). The breathing belts and heart sensor are tested separately later.

## 1. Set up the tablet (once)

1. Open the website, then Management > Settings > App updates > **Get the latest version**. The lock screen must show build **1.9.7**.
2. Settings > Hardware:
   - **Untick "Run the breathing trials"**. Task 2 then becomes the graph questions (sample graph) and the reading. The Pico is not needed, and the station check no longer looks for it.
   - Camera AI: **Live camera and model**.
3. Settings > Cloud: paste the Apps Script link and sync key. Redeploy `apps-script/Code.gs` as a **new version** first (it adds the Usability tab and the new columns).
4. Run the **Station check**. It must be green or yellow. Never use "Start anyway (practice)" for real students: practice sessions are left out of the statistics.

## 2. Which students

- Aim for **at least 30 students**, with **at least 6 per grade** (G8 to G12), so every grade has a box in the grade figure.
- Include students who **have and have not** studied the respiratory system. The form asks this ("Have you studied the respiratory system before?"), so nothing extra is needed.
- **Prep groups.** Before their test day, ask about **half of the students** to do **at least 2 Prep passages** in the Prep tab, signing in with their own student ID on the **same tablet**. The other half do no Prep. The app sorts students automatically:
  - No Prep;
  - Prep, did not check mistakes;
  - Prep, checked mistakes (went back to the passage for at least half of their wrong answers);
  - Prep, no mistakes.

  Decide who does Prep **by a fair rule** (for example, odd or even student ID), not by who volunteers. Otherwise keen students end up in one group, and the comparison shows keenness instead of Prep.

## 3. During each session

- One team member is the **operator**: runs the station check, does the operator steps, and taps "Completed normally" at the end. If something goes wrong, use the operator menu and **End session now** (it is saved as ended early and left out).
- A second team member is the **recorder**: they watch the board and write, for each placement, whether the piece was really correct or wrong. Afterwards they enter this in **Management > Review**. These answers are the truth for the "station vs recorder" confusion-matrix figure, which is the real-student test of the AI's accuracy.
- Do not help the student or tell them answers. The student reads, answers the questions and fills in the SUS on the tablet by themselves.

## 3b. When something goes wrong (build 1.9.8)

Never redo a test, and never change what a student answered. Mark the broken part instead: it stays in the data, but it is left out of the score and the statistics.

- **During the test:** press and hold for the operator menu, then **Flag a problem** with a short note (what happened, which piece). Let the test continue if you can. If the station cannot continue, choose **End session now**.
- **After the test:** go to Management > Review, open the session, and tick **Technical problem** on the broken part. This can be one placement, the full build, one graph question, one reading passage, or the SUS. Write what went wrong. The score is recalculated out of the parts that remain, and every change is listed under "Changes made in Review".
- **Technical problem** means something outside the student went wrong: the tablet moved, a marker fell off, the app froze, someone interrupted. A wrong verdict by the camera AI is **not** a technical problem. For that, mark the recorder's verdict, because it counts in the AI's accuracy.
- **Tablet switched off, page reloaded or app crashed:** after unlocking, Home shows the **Unfinished session** card. Choose **Keep the finished parts** to save it as ended early. Pieces it never reached are marked as a technical problem automatically, and everything already done still counts in the per-item statistics. Choose **Delete it** only if nothing useful was finished. A session ended early is left out of the per-student graphs, so if the student is still there and has time, a new full session is better.

## 4. After the sessions

1. Management > Review: enter the recorder's verdicts for every session.
2. Management > Statistics, source **This tablet** (or **Google Sheet** if several tablets were used). Download:
   - `Sessions.csv`
   - `Placements.csv`
   - `Answers.csv`
   - `Reading.csv`
   - `Prep.csv`
   - `Usability.csv`
3. Send these six files to make the figures, or run the script yourself:
   ```
   py poster/student_figs.py <folder with the csv files>
   ```
   It needs Python 3 with numpy and matplotlib. The figures appear in `poster/students/` as PNG and PDF.

## 5. The figures this data makes

| File | Shows |
| --- | --- |
| `fig_s01_prep` | Reading score by Prep group (box and dots), and reading score vs number of Prep passages |
| `fig_s02_hardest_organs` | Per organ: right first try, right after hint, wrong, no answer; plus full-build accuracy per organ |
| `fig_s03_grade_prior` | Anatomy score and reading score by grade, split by "studied before" |
| `fig_s04_sus` | Mean SUS with 95% CI on the Bangor et al. (2009) adjective scale, with every student as a dot |
| `fig_s05_questions` | Share correct for each graph question and for easy, intermediate and hard reading questions, against the guessing level |
| `fig_s06_ai_vs_recorder` | Confusion matrix: station's verdict vs the recorder's verdict, with agreement and 95% CI |

Only valid, completed, non-simulated sessions are used. If the files contain only demo or simulated sessions, every figure is stamped "DEMO DATA - not real students".
