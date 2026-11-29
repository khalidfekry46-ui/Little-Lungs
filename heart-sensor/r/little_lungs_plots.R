# LITTLE LUNGS - poster figures in R (real data, pilot, one participant P01)
#
# How to run: open this file in RStudio (or R), then Session > Set Working Directory >
# To Source File Location, and run everything (Ctrl+Shift+Enter). The PNG files appear in this folder.
# Needs the ggplot2 package (installed automatically the first time).
#
# Files read (made from the real recordings in ../data by the Python analysis):
#   beats.csv          one row per heartbeat: condition, time_s, bpm, artifact
#   windows.csv        sensor vs hand count per 30-s window
#   pulse_snippet.csv  20 s of the raw light signal during paced breathing, 100 readings a second
#   calib_1.csv        (optional) slide-pot calibration from logger.py MODE = "calibrate"

if (!requireNamespace("ggplot2", quietly = TRUE)) install.packages("ggplot2")
library(ggplot2)

blue  <- "#1565c0"
green <- "#2e7d32"
red   <- "#c62828"
pilot <- "Pilot data, one participant (P01). MAX30100 fingertip sensor, 100 readings per second."

theme_ll <- theme_minimal(base_size = 13) +
  theme(plot.title = element_text(face = "bold", size = 15),
        plot.subtitle = element_text(colour = "grey30"),
        plot.caption = element_text(colour = "grey45", hjust = 0),
        strip.text = element_text(face = "bold", hjust = 0, size = 13),
        panel.grid.minor = element_blank(),
        legend.position = "none")

# ---------------------------------------------------------------- 1. Paced vs normal breathing
beats <- read.csv("beats.csv")
beats$artifact <- as.logical(beats$artifact)
beats$condition <- factor(beats$condition,
                          levels = c("Normal breathing", "Paced breathing (4 s in / 4 s out)"))
good <- subset(beats, !artifact)
bad  <- subset(beats, artifact)

stats <- do.call(rbind, lapply(split(good, good$condition), function(d) {
  data.frame(condition = d$condition[1],
             label = sprintf("mean %.0f bpm   |   range %.0f to %.0f bpm   |   SD %.1f bpm",
                             mean(d$bpm), min(d$bpm), max(d$bpm), sd(d$bpm)))
}))

p1 <- ggplot(good, aes(time_s, bpm, colour = condition)) +
  geom_line(linewidth = 0.7, alpha = 0.45) +
  geom_point(aes(fill = condition), shape = 21, colour = "white", size = 3.2, stroke = 0.7) +
  geom_point(data = bad, aes(time_s, bpm), inherit.aes = FALSE,
             shape = 4, colour = "grey60", size = 2.4, stroke = 0.9) +
  geom_text(data = stats, aes(x = Inf, y = Inf, label = label), inherit.aes = FALSE,
            hjust = 1.02, vjust = 1.5, size = 3.7, colour = "grey25") +
  facet_wrap(~ condition, ncol = 1) +
  scale_colour_manual(values = c(blue, green)) +
  scale_fill_manual(values = c(blue, green)) +
  scale_x_continuous(breaks = seq(0, 70, 10)) +
  coord_cartesian(ylim = c(50, 108)) +
  labs(title = "Slow paced breathing makes the heart rate rise and fall with every breath",
       subtitle = "Each dot is one heartbeat. Grey crosses = beat-timing errors (left out).",
       x = "Time (s)", y = "Heart rate (beats per minute)",
       caption = paste(pilot, "Heart rate of each beat = 60 / time since the previous beat.")) +
  theme_ll
ggsave("fig_paced_vs_normal.png", p1, width = 11, height = 7, dpi = 300, bg = "white")

# ---------------------------------------------------------------- 2. Every sensor reading: the pulse wave
pulse <- read.csv("pulse_snippet.csv")
pulse$is_beat <- as.logical(pulse$is_beat)
p2 <- ggplot(pulse, aes(time_s, pulse)) +
  geom_point(colour = green, size = 0.9, alpha = 0.55) +
  geom_point(data = subset(pulse, is_beat), colour = red, size = 3.4) +
  labs(title = "Every sensor reading: the pulse wave during paced breathing",
       subtitle = "2,000 dots = 20 s at 100 readings per second (infrared light, filtered 0.7-3.5 Hz). Red = detected heartbeat.",
       x = "Time (s)", y = "Pulse signal (light change, filtered)",
       caption = pilot) +
  theme_ll
ggsave("fig_pulse_every_reading.png", p2, width = 11, height = 4.5, dpi = 300, bg = "white")

# ---------------------------------------------------------------- 3. Sensor vs hand count
w <- read.csv("windows.csv")
w$recording <- factor(w$recording, levels = c("rest", "paced", "exercise"),
                      labels = c("Rest", "Paced breathing", "After exercise"))
d <- w$sensor_bpm - w$hand_bpm
note <- sprintf("%d of %d windows within 4 bpm\nmean absolute difference %.1f bpm",
                sum(abs(d) <= 4), nrow(w), mean(abs(d)))
p3 <- ggplot(w, aes(hand_bpm, sensor_bpm)) +
  geom_abline(slope = 1, intercept = 0, linetype = "dashed", colour = "grey50") +
  annotate("text", x = 92, y = 94.5, label = "perfect agreement", angle = 45, colour = "grey45", size = 3.6) +
  geom_point(aes(fill = recording), shape = 21, colour = "white", size = 5, stroke = 0.9) +
  annotate("text", x = 61, y = 94, label = note, hjust = 0, vjust = 1, size = 3.8, colour = "grey25") +
  scale_fill_manual(values = c(blue, green, red), name = NULL) +
  coord_equal(xlim = c(60, 96), ylim = c(60, 96)) +
  labs(title = "Sensor vs pulse counted by hand",
       subtitle = "Each dot = one 30-second window (beats x 2).",
       x = "Hand count, radial pulse (bpm)", y = "MAX30100 sensor (bpm)",
       caption = paste(pilot, "\nA hand count is a weak reference; a pulse oximeter is needed for an accuracy figure.")) +
  theme_ll + theme(legend.position = "bottom")
ggsave("fig_sensor_vs_hand.png", p3, width = 7, height = 7.5, dpi = 300, bg = "white")

# ---------------------------------------------------------------- 3b. Accuracy against the hand count
# error = sensor - hand count, one value per 30-s window
acc <- function(sensor, hand) {
  e <- sensor - hand; n <- length(e)
  bias <- mean(e); s <- sd(e); tq <- qt(0.975, n - 1)
  data.frame(windows = n,
             bias_bpm = bias,                                   # average error (+ = sensor reads higher)
             bias_95CI_low = bias - tq * s / sqrt(n),
             bias_95CI_high = bias + tq * s / sqrt(n),
             SD_of_error = s,
             limits_of_agreement_low = bias - 1.96 * s,         # 95% of single readings expected in this range
             limits_of_agreement_high = bias + 1.96 * s,
             MAE_bpm = mean(abs(e)),                            # mean absolute error
             RMSE_bpm = sqrt(mean(e^2)),
             MAPE_percent = 100 * mean(abs(e) / hand),          # mean absolute percentage error
             accuracy_percent = 100 - 100 * mean(abs(e) / hand),
             within_5_bpm = sum(abs(e) <= 5),
             pearson_r = cor(sensor, hand))
}
w$first <- w$window == 1
tab <- rbind(cbind(set = "All 8 windows", acc(w$sensor_bpm, w$hand_bpm)),
             cbind(set = "Without first windows", acc(w$sensor_bpm[!w$first], w$hand_bpm[!w$first])))
tab_out <- tab; tab_out[, -1] <- round(tab_out[, -1], 2)
write.csv(tab_out, "accuracy_table.csv", row.names = FALSE)
print(tab_out)

a <- tab[1, ]
w$mean2 <- (w$sensor_bpm + w$hand_bpm) / 2
w$err <- w$sensor_bpm - w$hand_bpm
lines <- data.frame(y = c(a$bias_bpm, a$limits_of_agreement_low, a$limits_of_agreement_high),
                    lab = c(sprintf("bias %+.1f bpm", a$bias_bpm),
                            sprintf("-1.96 SD: %.1f", a$limits_of_agreement_low),
                            sprintf("+1.96 SD: %+.1f", a$limits_of_agreement_high)),
                    lt = c("solid", "dashed", "dashed"))
summary_txt <- sprintf("MAE %.1f bpm  |  RMSE %.1f bpm  |  MAPE %.1f%%  |  %d of %d within 5 bpm",
                       a$MAE_bpm, a$RMSE_bpm, a$MAPE_percent, a$within_5_bpm, a$windows)
p5 <- ggplot(w, aes(mean2, err)) +
  annotate("rect", xmin = -Inf, xmax = Inf, ymin = a$limits_of_agreement_low, ymax = a$limits_of_agreement_high,
           fill = "grey92") +
  geom_hline(yintercept = 0, colour = "grey70") +
  geom_hline(data = lines, aes(yintercept = y, linetype = lt), colour = "grey30", linewidth = 0.6) +
  geom_text(data = lines, aes(x = Inf, y = y, label = lab), inherit.aes = FALSE, hjust = 1.05, vjust = -0.5,
            size = 3.5, colour = "grey25") +
  geom_point(aes(fill = recording, shape = first), colour = "white", size = 5, stroke = 0.9) +
  scale_fill_manual(values = c(blue, green, red), name = NULL) +
  scale_shape_manual(values = c(`FALSE` = 21, `TRUE` = 22), labels = c("later window", "first window"), name = NULL) +
  scale_linetype_identity() +
  guides(fill = guide_legend(override.aes = list(shape = 21))) +
  labs(title = "How far the sensor is from the hand count (Bland-Altman)",
       subtitle = summary_txt,
       x = "Average of sensor and hand count (bpm)", y = "Sensor - hand count (bpm)",
       caption = paste(pilot, "\nShaded band = 95% limits of agreement. Each dot = one 30-s window.")) +
  theme_ll + theme(legend.position = "bottom")
ggsave("fig_bland_altman.png", p5, width = 9, height = 6, dpi = 300, bg = "white")

# ---------------------------------------------------------------- 4. Slide-pot calibration curve (belts)
# Runs only when calib_1.csv exists (from logger.py with MODE = "calibrate": mm, adc_mean, adc_sd).
if (file.exists("calib_1.csv")) {
  cal <- read.csv("calib_1.csv")
  fit <- lm(adc_mean ~ mm, data = cal)
  r2  <- summary(fit)$r.squared
  eq  <- sprintf("reading = %.0f x mm + %.0f\nR² = %.4f", coef(fit)[2], coef(fit)[1], r2)
  p4 <- ggplot(cal, aes(mm, adc_mean)) +
    geom_smooth(method = "lm", formula = y ~ x, colour = "grey25", fill = "grey85", linewidth = 0.8) +
    geom_errorbar(aes(ymin = adc_mean - adc_sd, ymax = adc_mean + adc_sd), width = 0.8, colour = blue) +
    geom_point(shape = 21, fill = blue, colour = "white", size = 4, stroke = 0.8) +
    annotate("text", x = min(cal$mm), y = max(cal$adc_mean), label = eq, hjust = 0, vjust = 1, size = 4) +
    labs(title = "Slide potentiometer calibration",
         subtitle = "Each dot = mean of 50 readings at one slider position; bars = ± 1 SD.",
         x = "Slider position (mm)", y = "Pico reading (0-65535)") +
    theme_ll
  ggsave("fig_slider_calibration.png", p4, width = 8, height = 5.5, dpi = 300, bg = "white")
}

cat("Done. Figures saved in", getwd(), "\n")
