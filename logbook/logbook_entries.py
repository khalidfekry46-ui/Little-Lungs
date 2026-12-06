"""Khalid Walid's logbook entries, Grade 12 Semester 1 2026/2027, Group 29336 (Two Lungs).
Each day: (date, estimated, bullets, figures). estimated=True marks a date that still has to be checked
against the team's chat or calendar; the builder highlights it in yellow."""

FIGS = {
    1: "First cardboard draft of the chest board",
    2: "Marker colours chosen for painting the organs",
    3: "Windpipe piece during construction",
    4: "Painted right lung piece",
    5: "Painted heart and diaphragm pieces",
    6: "Measuring the organ zones on the wooden board",
    7: "Board with magnets and ArUco markers",
    8: "Fully assembled chest board",
    9: "Sample of the photo dataset",
    10: "App showing what the AI sees in each zone",
    11: "Image classification pipeline",
    12: "What MobileNetV2 sees at each depth",
    13: "Wiring the Raspberry Pi Pico W",
    14: "Slide potentiometer and XL4015 buck converter",
    15: "Testing the MG996R servo",
    16: "Breathing belt worn on the abdomen",
    17: "Balloon lung model (A) and belt mechanism (B)",
    18: "Analysing heart sensor data in RStudio",
    19: "Phone page for the reading and graph quiz",
    20: "Belt test labelling each breath",
    21: "Materials table design",
    22: "Printed AI rubric for the exhibition",
    23: "Final Two Lungs poster",
}
# Figures that span the middle of the page; every other figure sits on the right beside the text.
CENTER = {2, 11, 12, 13, 18, 20, 21, 23}

WEEKS = [
    (1, "20 Sep – 24 Sep 2026", [
        ("21/9/2026", True, [
            "The Grade 12 capstone challenge was announced. I formed the team with Mahmoud Mohamed and Hamza Ahmed and set the rules for our communication.",
            "Researched the Egypt grand challenges and chose improving the scientific and technological environment for all as the main challenge of the project.",
        ], []),
        ("23/9/2026", True, [
            "Wrote the section about overcrowded classrooms in the portfolio, using the data on the number of students per class in Egyptian public schools.",
        ], []),
    ]),
    (2, "27 Sep – 1 Oct 2026", [
        ("28/9/2026", True, [
            "Researched the lack of interactive and automated assessment tools in schools and identified 3 topics about the problem and 3 about the solution.",
            "Wrote 2 of the researched topics in the research section of the portfolio.",
        ], []),
        ("1/10/2026", False, [
            "Suggested the first idea of the project: a learning station with lung, heart and brain tests, a fixed front camera and a tablet that gives the instructions.",
        ], []),
    ]),
    (3, "4 Oct – 8 Oct 2026", [
        ("3/10/2026", False, [
            "Redesigned the idea into one chest anatomy assembly station: a vertical board, five organ pieces, a Huawei tablet that runs the AI and a Raspberry Pi Pico.",
        ], []),
        ("7/10/2026", True, [
            "Agreed with the team on the two tasks of the station: organ assembly graded by the camera, then breathing and heart rate measured by sensors.",
        ], []),
    ]),
    (4, "11 Oct – 15 Oct 2026", [
        ("12/10/2026", True, [
            "Wrote the design requirements: placement accuracy, breath labelling accuracy, heart rate within ±5 bpm, response time, cloud storage and usability measured by the SUS questionnaire.",
        ], []),
        ("14/10/2026", True, [
            "Completed selection of prototype section in the portfolio.",
            "Filled the review panel and presented the idea to our capstone teachers with the team.",
        ], []),
    ]),
    (5, "18 Oct – 22 Oct 2026", [
        ("19/10/2026", True, [
            "Made the list of materials to buy: Raspberry Pi Pico W, MG996R servo, MAX30100 sensor, slide potentiometer, XL4015 converter and three 18650 cells.",
        ], []),
        ("21/10/2026", True, [
            "Built the first cardboard draft of the chest board to test the size and the position of each organ, as shown in figure 1.",
        ], [1]),
    ]),
    (6, "25 Oct – 29 Oct 2026", [
        ("26/10/2026", True, [
            "Ordered the wooden human chest board from a carpenter shop, with a raised stage that holds the tablet in front of the board.",
        ], []),
        ("28/10/2026", True, [
            "Chose and bought the marker colours for painting the organ pieces (figure 2).",
            "Started building the windpipe piece from recycled cardboard, as shown in figure 3.",
        ], [2, 3]),
    ]),
    (7, "1 Nov – 5 Nov 2026", [
        ("2/11/2026", True, [
            "Cut the lungs, heart and diaphragm pieces from recycled cardboard and gave both lungs the same colour but different shapes.",
        ], []),
        ("4/11/2026", True, [
            "Fixed 10 neodymium magnets on the board to hold the five organ pieces in their places.",
        ], []),
    ]),
    (8, "8 Nov – 12 Nov 2026", [
        ("10/11/2026", False, [
            "Started building the station app as a website on GitHub Pages, with the student form, the operator PIN and the pages of both tasks.",
            "Added an on-screen assistant that reads the instructions of every page aloud and shows them as text.",
        ], []),
        ("12/11/2026", True, [
            "Planned the test flow with the team: Task 1 (anatomy assembly) first, then Task 2 (breathing and heart rate), with the score given out of 10.",
        ], []),
    ]),
    (9, "15 Nov – 19 Nov 2026", [
        ("15/11/2026", False, [
            "Painted the lung pieces with glossy paint and drew the bronchi and blood vessels on them, as shown in figure 4.",
            "Painted the heart and the diaphragm pieces (figure 5).",
        ], [4, 5]),
        ("18/11/2026", False, [
            "Measured the five organ zones on the wooden board (figure 6) and glued four ArUco markers in its corners (figure 7).",
            "Added a board check to the app that finds the markers, straightens the board and cuts out each zone.",
        ], [6, 7]),
        ("19/11/2026", False, [
            "Collected photo sessions 1 and 2 with the team on the assembled board (figure 8), changing the phone, the lamp and the camera tilt.",
            "Organized the photos into 10 categories (figure 9) and checked in the app what the AI sees in each zone (figure 10).",
        ], [8, 9, 10]),
        ("20/11/2026", False, [
            "Chose MobileNetV2 for transfer learning, because training a model from zero needs far more photos than the team had (figures 11 and 12).",
            "Trained a small network on the 1,280 features that MobileNetV2 gives for every zone picture.",
        ], [11, 12]),
    ]),
    (10, "22 Nov – 26 Nov 2026", [
        ("22/11/2026", False, [
            "Collected session 3 (desk lamp, tilted camera) and two videos of hands moving over the board.",
            "Checked the labels of the photos with the team, fixed 45 of them and retrained the model.",
        ], []),
        ("23/11/2026", False, [
            "Collected session 4 and kept session 5 (40 photos) apart as unseen test data. Set the 80% rule, so unsure zones go to the operator.",
            "Wired the Pico W, the slide potentiometer, the XL4015 converter and the servo, and connected the Pico to the tablet over Bluetooth (figures 13, 14 and 15).",
        ], [13, 14, 15]),
        ("24/11/2026", False, [
            "Made the camera wait for a still board and stop the student's clock when a corner marker is covered.",
            "Built the first breathing belt from a strap, a cord and a rubber band, as shown in figure 16.",
        ], [16]),
        ("25/11/2026", True, [
            "Built the balloon lung model from a plastic jar, two balloons and straws, with a rubber sheet as the diaphragm (figure 17).",
            "Connected the rubber diaphragm to the servo, so it moves down with the student's belly breaths and air flows into the balloons.",
        ], [17]),
    ]),
    (11, "29 Nov – 3 Dec 2026", [
        ("29/11/2026", False, [
            "Recorded a heart-rate pilot with the MAX30100 and analysed it in RStudio against pulses counted by hand (figure 18).",
            "Finalized the four design requirements of the project with the team.",
        ], [18]),
        ("30/11/2026", False, [
            "Prepared the data collection: printable recording sheets and the SUS questionnaire.",
            "Built a phone page where students answer the reading and graph questions on their own phones (figure 19).",
        ], [19]),
        ("1/12/2026", False, [
            "Built the belt test page, which labels every breath as belly or chest from one abdomen belt after three practice breaths (figure 20).",
            "Made the analysis figures: what MobileNetV2 sees, the clusters of the 10 categories, the confidence plot and the heart-rate steps.",
        ], [20]),
        ("2/12/2026", False, [
            "Made the classifier results table, the circuit diagram and the new “Two Lungs” title banner for the poster.",
            "Drew the diagram of the balloon lung model and the belt mechanism for the analysis section.",
        ], []),
        ("3/12/2026", False, [
            "Designed the materials table with a photo of every component, as shown in figure 21.",
            "Wrote the analysis, the conclusions and the recommendation sections, and made the learning outcomes table.",
        ], [21]),
    ]),
    (12, "6 Dec – 10 Dec 2026", [
        ("6/12/2026", False, [
            "Designed the AI rubric diagram for the exhibition and printed a hardcopy of it (figure 22).",
            "Revised the abstract, the results and the learning outcomes, and finalized the design of the poster (figure 23).",
            "Organized the evidence photos and wrote the logbook.",
        ], [22, 23]),
    ]),
]
