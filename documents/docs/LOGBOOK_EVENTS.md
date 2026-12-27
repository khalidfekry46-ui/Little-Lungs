# Two Lungs: series of events

Group 29336, Grade 12, Semester 1 2026/2027. Khalid Walid, Mahmoud Mohamed, Hamza Ahmed.

A short, week by week summary of how the project was built, taken from the logbook entries and the repository history. Dates marked with * are estimates that still need checking against the team chat.

Evidence photos: [Khalid Walid photos, in the Capstone G12 folder (Google Drive)](https://drive.google.com/drive/folders/10-VDzIqJBare27ko-8X8o_2Rst8DuC36)

## Phases

| Phase | Weeks | What happened |
| --- | --- | --- |
| Problem and research | 1 to 2 | Team formed, Egypt grand challenges, overcrowded classrooms, first station idea |
| Solution and design requirements | 3 to 4 | Chest assembly station chosen, prior solutions (AEducaAR, ChillFish), design requirements, review panel |
| Building the station | 5 to 9 | Materials list, cardboard draft, wooden board, painted organ pieces, magnets and ArUco markers |
| App and AI | 8 to 10 | Station app on GitHub Pages, five photo sessions, MobileNetV2 transfer learning, 80% confidence rule, live camera checks |
| Sensors and belt | 10 to 11 | Pico W wiring and Bluetooth, balloon lung model moved by the servo, breathing belt, heart-rate pilot in RStudio, belt test page |
| Poster and portfolio | 11 to 12 | Analysis figures, results and materials tables, analysis, conclusions, recommendation, phone quiz page, AI rubric hardcopy for the exhibition, final poster |

## Week by week

### Week 1 (20 Sep – 24 Sep 2026)

**21/9/2026***
- The Grade 12 capstone challenge was announced. I formed the team with Mahmoud Mohamed and Hamza Ahmed and set the rules for our communication.
- Researched the Egypt grand challenges and chose improving the scientific and technological environment for all as the main challenge of the project.

**23/9/2026***
- Wrote the section about overcrowded classrooms in the portfolio, using the data on the number of students per class in Egyptian public schools.

### Week 2 (27 Sep – 1 Oct 2026)

**28/9/2026***
- Researched the lack of interactive and automated assessment tools in schools and identified 3 topics about the problem and 3 about the solution.
- Wrote 2 of the researched topics in the research section of the portfolio.

**1/10/2026**
- Suggested the first idea of the project: a learning station with lung, heart and brain tests, a fixed front camera and a tablet that gives the instructions.

### Week 3 (4 Oct – 8 Oct 2026)

**3/10/2026**
- Redesigned the idea into one chest anatomy assembly station: a vertical board, five organ pieces, a Huawei tablet that runs the AI and a Raspberry Pi Pico.

**7/10/2026***
- Agreed with the team on the two tasks of the station: organ assembly graded by the camera, then breathing and heart rate measured by sensors.

### Week 4 (11 Oct – 15 Oct 2026)

**12/10/2026***
- Wrote the design requirements: placement accuracy, breath labelling accuracy, heart rate within ±5 bpm, response time, cloud storage and usability measured by the SUS questionnaire.

**14/10/2026***
- Completed selection of prototype section in the portfolio.
- Filled the review panel and presented the idea to our capstone teachers with the team.

### Week 5 (18 Oct – 22 Oct 2026)

**19/10/2026***
- Made the list of materials to buy: Raspberry Pi Pico W, MG996R servo, MAX30100 sensor, slide potentiometer, XL4015 converter and three 18650 cells.

**21/10/2026***
- Built the first cardboard draft of the chest board to test the size and the position of each organ, as shown in figure 1.
  - Evidence: [Figure 1: First cardboard draft of the chest board](https://drive.google.com/file/d/1HHRHatz5vM-F9jhbiT-r4-puygx_1IT-/view)

### Week 6 (25 Oct – 29 Oct 2026)

**26/10/2026***
- Ordered the wooden human chest board from a carpenter shop, with a raised stage that holds the tablet in front of the board.

**28/10/2026***
- Chose and bought the marker colours for painting the organ pieces (figure 2).
- Started building the windpipe piece from recycled cardboard, as shown in figure 3.
  - Evidence: [Figure 2: Marker colours chosen for painting the organs](https://drive.google.com/file/d/1mtMF7ysUiBEBXIhRAhAuZdbSOHVKEB4w/view)
  - Evidence: [Figure 3: Windpipe piece during construction](https://drive.google.com/file/d/1bV4qpuyGPAVacNcZsMFG5QXNovToAT9m/view)

### Week 7 (1 Nov – 5 Nov 2026)

**2/11/2026***
- Cut the lungs, heart and diaphragm pieces from recycled cardboard and gave both lungs the same colour but different shapes.

**4/11/2026***
- Fixed 10 neodymium magnets on the board to hold the five organ pieces in their places.

### Week 8 (8 Nov – 12 Nov 2026)

**10/11/2026**
- Started building the station app as a website on GitHub Pages, with the student form, the operator PIN and the pages of both tasks.
- Added an on-screen assistant that reads the instructions of every page aloud and shows them as text.

**12/11/2026***
- Planned the test flow with the team: Task 1 (anatomy assembly) first, then Task 2 (breathing and heart rate), with the score given out of 10.

### Week 9 (15 Nov – 19 Nov 2026)

**15/11/2026**
- Painted the lung pieces with glossy paint and drew the bronchi and blood vessels on them, as shown in figure 4.
- Painted the heart and the diaphragm pieces (figure 5).
  - Evidence: [Figure 4: Painted right lung piece](https://drive.google.com/file/d/1_4WfoIx3Utc-EoWVref4pXCnSdB9itgV/view)
  - Evidence: [Figure 5: Painted heart and diaphragm pieces](https://drive.google.com/file/d/18W36IKA0he_vHlfmWZH_RV8y0yaSF4bq/view)

**18/11/2026**
- Measured the five organ zones on the wooden board (figure 6) and glued four ArUco markers in its corners (figure 7).
- Added a board check to the app that finds the markers, straightens the board and cuts out each zone.
  - Evidence: [Figure 6: Measuring the organ zones on the wooden board](https://drive.google.com/file/d/19MKYoGoC1Zc80gUxH4hnDjdAhYUa7KGM/view)
  - Evidence: [Figure 7: Board with magnets and ArUco markers](https://drive.google.com/file/d/11UoIPr_F1i1xEjPM3onihSLmDs2MV2yv/view)

**19/11/2026**
- Collected photo sessions 1 and 2 with the team on the assembled board (figure 8), changing the phone, the lamp and the camera tilt.
- Organized the photos into 10 categories (figure 9) and checked in the app what the AI sees in each zone (figure 10).
  - Evidence: [Figure 8: Fully assembled chest board](https://drive.google.com/file/d/1tJu4a-Gkf-mLTE1jFXc984Z-7_N0iCjM/view)
  - Evidence: [Figure 9: Sample of the photo dataset](https://drive.google.com/file/d/1OYj7MyrtTZ5EDX-28IrBn1BnuLwsNGIx/view)
  - Evidence: [Figure 10: App showing what the AI sees in each zone](https://drive.google.com/file/d/1i3Wi1mLQ8RoRkKXuDDoKw4nXMbV-ZCGE/view)

**20/11/2026**
- Chose MobileNetV2 for transfer learning, because training a model from zero needs far more photos than the team had (figures 11 and 12).
- Trained a small network on the 1,280 features that MobileNetV2 gives for every zone picture.
  - Evidence: [Figure 11: Image classification pipeline](https://drive.google.com/file/d/1I-_oBUidT_NDTIlu1VlsQsWNziWvbaBe/view)
  - Evidence: [Figure 12: What MobileNetV2 sees at each depth](https://drive.google.com/file/d/1qpCF-Ri4iHkN9MgaA0Gz5pXnOKSt6SOG/view)

### Week 10 (22 Nov – 26 Nov 2026)

**22/11/2026**
- Collected session 3 (desk lamp, tilted camera) and two videos of hands moving over the board.
- Checked the labels of the photos with the team, fixed 45 of them and retrained the model.

**23/11/2026**
- Collected session 4 and kept session 5 (40 photos) apart as unseen test data. Set the 80% rule, so unsure zones go to the operator.
- Wired the Pico W, the slide potentiometer, the XL4015 converter and the servo, and connected the Pico to the tablet over Bluetooth (figures 13, 14 and 15).
  - Evidence: [Figure 13: Wiring the Raspberry Pi Pico W](https://drive.google.com/file/d/1gSQMH8vZc-27Onr9Oruh8WmO_EaivXwz/view)
  - Evidence: [Figure 14: Slide potentiometer and XL4015 buck converter](https://drive.google.com/file/d/1EW2zDkd321qPTJ32S524qZsDdiU-9mlO/view)
  - Evidence: [Figure 15: Testing the MG996R servo](https://drive.google.com/file/d/1tf4l7dkahX1eCBCG9JZog1NJkhwFbKXy/view)

**24/11/2026**
- Made the camera wait for a still board and stop the student's clock when a corner marker is covered.
- Built the first breathing belt from a strap, a cord and a rubber band, as shown in figure 16.
  - Evidence: [Figure 16: Breathing belt worn on the abdomen](https://drive.google.com/file/d/11jQH-bgSyVzbekK2WtVgNNpH9fghCaVc/view)

**25/11/2026***
- Built the balloon lung model from a plastic jar, two balloons and straws, with a rubber sheet as the diaphragm (figure 17).
- Connected the rubber diaphragm to the servo, so it moves down with the student's belly breaths and air flows into the balloons.
  - Evidence: [Figure 17: Balloon lung model (A) and belt mechanism (B)](https://drive.google.com/file/d/1xEgmJxuyTar1w0VHt1T4zNHRljI80jUo/view)

### Week 11 (29 Nov – 3 Dec 2026)

**29/11/2026**
- Recorded a heart-rate pilot with the MAX30100 and analysed it in RStudio against pulses counted by hand (figure 18).
- Finalized the four design requirements of the project with the team.
  - Evidence: [Figure 18: Analysing heart sensor data in RStudio](https://drive.google.com/file/d/1iy8JyI8x9VZ34KkBEDIrl8Rdrbt0cZ4s/view)

**30/11/2026**
- Prepared the data collection: printable recording sheets and the SUS questionnaire.
- Built a phone page where students answer the reading and graph questions on their own phones (figure 19).
  - Evidence: [Figure 19: Phone page for the reading and graph quiz](https://drive.google.com/file/d/1v72rVxIUiurj5NFORgMexBfwnWOougB8/view)

**1/12/2026**
- Built the belt test page, which labels every breath as belly or chest from one abdomen belt after three practice breaths (figure 20).
- Made the analysis figures: what MobileNetV2 sees, the clusters of the 10 categories, the confidence plot and the heart-rate steps.
  - Evidence: [Figure 20: Belt test labelling each breath](https://drive.google.com/file/d/1RLPlq8ZFOfLsZMvk5_efLhJfBiNS1akO/view)

**2/12/2026**
- Made the classifier results table, the circuit diagram and the new “Two Lungs” title banner for the poster.
- Drew the diagram of the balloon lung model and the belt mechanism for the analysis section.

**3/12/2026**
- Designed the materials table with a photo of every component, as shown in figure 21.
- Wrote the analysis, the conclusions and the recommendation sections, and made the learning outcomes table.
  - Evidence: [Figure 21: Materials table design](https://drive.google.com/file/d/1R-_SYWXQ3xAY4C1R_xK4lceUxBKgaWIv/view)

### Week 12 (6 Dec – 10 Dec 2026)

**6/12/2026**
- Designed the AI rubric diagram for the exhibition and printed a hardcopy of it (figure 22).
- Revised the abstract, the results and the learning outcomes, and finalized the design of the poster (figure 23).
- Organized the evidence photos and wrote the logbook.
  - Evidence: Figure 22: Printed AI rubric for the exhibition (photo still to be added)
  - Evidence: [Figure 23: Final Two Lungs poster](https://drive.google.com/file/d/1lBxQwZEExBrETlhgb2jxrEQ-U02QXp2O/view)
