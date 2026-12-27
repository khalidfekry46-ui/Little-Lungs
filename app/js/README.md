# js

How the app works: the test, camera checks and scoring.

| File | What it is |
| --- | --- |
| `accounts.js` | Student passwords, stored scrambled and never uploaded |
| `admin.js` | Home, History and the Management pages for the operator |
| `analysis.js` | Works out the statistics from the saved tests |
| `app.js` | Starts the app and asks for the operator PIN |
| `art.js` | Draws Verity, the lungs and the heart in code |
| `aruco.js` | Finds the 4 corner squares and cuts out the 5 organ spots |
| `audio.js` | Plays Verity's voice clips |
| `board.js` | Checks the camera, corner squares and spots before a test |
| `collect.js` | Takes and labels the photos used to train the AI |
| `config.js` | Every instruction, question and time limit in the test |
| `data.js` | Scores the test and prepares the tables for Google Sheets |
| `demo.js` | Makes pretend sessions to try the statistics page (not results) |
| `graphs.js` | Draws the heart-rate and breathing graphs |
| `live.js` | Evaluator test: shows the AI's confidence and the timers live |
| `passages.js` | The reading passages and their questions |
| `pico.js` | Receives belt and heart readings from the Pico over Bluetooth |
| `prep.js` | Prep: practice passages before the test |
| `reading.js` | Reading part: picks easier or harder passages and scores them |
| `sync.js` | Sends results to Google Sheets |
| `test.js` | Runs the whole test, page by page |
| `tour.js` | The animated 12-step walkthrough |
| `ui.js` | Shared screen parts: page layout, timer, PIN pad |
| `util.js` | Shared tools: the test clock and saving on the tablet |
| `vision.js` | Watches the camera and decides if a piece is correct |
| `zoneai.js` | Runs the AI on each spot and gives its confidence |
