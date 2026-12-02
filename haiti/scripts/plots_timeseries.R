# Haiti food price time series plots
# Time series plots by commodity, by market, and for each market-commodity pair,
# from the FEWS NET/CNSA panel. Prices are nominal HTG per kg (or per litre for oil).
# Note: where a cell holds several product variants, the plotted value is their median
# (see haiti/docs/DATA_AUDIT.md).

required_packages <- c("readr", "dplyr", "ggplot2", "stringr", "lubridate", "scales")
missing_packages <- required_packages[!sapply(required_packages, requireNamespace, quietly = TRUE)]
if (length(missing_packages) > 0) {
  install.packages(missing_packages, repos = "https://cloud.r-project.org")
}

library(readr)
library(dplyr)
library(ggplot2)
library(stringr)
library(lubridate)
library(scales)

# Run from the repository root:  Rscript haiti/scripts/plots_timeseries.R
input_file <- file.path("haiti", "data", "fewsnet_cnsa_market_panel.csv.gz")
if (!file.exists(input_file)) stop("Run from the repository root; cannot find ", input_file)

slugify <- function(x) {
  x |>
    str_to_lower() |>
    str_replace_all("[^a-z0-9]+", "_") |>
    str_replace_all("^_+|_+$", "")
}

output_dir <- file.path("haiti", "results", "timeseries_plots")
dir.create(output_dir, showWarnings = FALSE, recursive = TRUE)
dir.create(file.path(output_dir, "commodity_plots"), showWarnings = FALSE)
dir.create(file.path(output_dir, "market_plots"), showWarnings = FALSE)
dir.create(file.path(output_dir, "market_commodity_individual_plots"), showWarnings = FALSE)

df <- read_csv(input_file, show_col_types = FALSE) |>
  mutate(period_month = as.Date(period_month))

panel <- df |>
  group_by(market_name, model_commodity, model_commodity_label, period_month) |>
  summarise(
    price_htg = median(median_price_htg_per_common_unit, na.rm = TRUE),
    price_usd = median(median_price_usd_per_common_unit, na.rm = TRUE),
    n_rows = dplyr::n(),
    .groups = "drop"
  )

coverage_summary <- panel |>
  group_by(market_name, model_commodity_label) |>
  summarise(
    observed_months = n_distinct(period_month),
    start_month = min(period_month, na.rm = TRUE),
    end_month = max(period_month, na.rm = TRUE),
    average_price_htg = mean(price_htg, na.rm = TRUE),
    latest_price_htg = price_htg[which.max(period_month)],
    .groups = "drop"
  )

write_csv(coverage_summary, file.path(output_dir, "timeseries_coverage_summary.csv"))

# Commodity plots across markets
for (comm in sort(unique(panel$model_commodity_label))) {
  dd <- panel |> filter(model_commodity_label == comm)
  p <- ggplot(dd, aes(x = period_month, y = price_htg, color = market_name)) +
    geom_line(linewidth = 0.7, alpha = 0.9) +
    labs(
      title = paste0(comm, ": monthly price trends across Haitian markets"),
      x = "Month",
      y = "Median price (HTG per common unit)",
      color = "Market"
    ) +
    scale_x_date(date_breaks = "2 years", date_labels = "%Y") +
    theme_minimal(base_size = 12) +
    theme(legend.position = "bottom")
  ggsave(file.path(output_dir, "commodity_plots", paste0("commodity_", slugify(comm), "_all_markets_timeseries.png")), p, width = 12, height = 7, dpi = 300)
}

# Market plots across commodities
for (mkt in sort(unique(panel$market_name))) {
  dd <- panel |> filter(market_name == mkt)
  p <- ggplot(dd, aes(x = period_month, y = price_htg, color = model_commodity_label)) +
    geom_line(linewidth = 0.7, alpha = 0.9) +
    labs(
      title = paste0(mkt, ": monthly price trends by commodity"),
      x = "Month",
      y = "Median price (HTG per common unit)",
      color = "Commodity"
    ) +
    scale_x_date(date_breaks = "2 years", date_labels = "%Y") +
    theme_minimal(base_size = 12) +
    theme(legend.position = "bottom")
  ggsave(file.path(output_dir, "market_plots", paste0("market_", slugify(mkt), "_all_commodities_timeseries.png")), p, width = 12, height = 7, dpi = 300)
}

# Individual market-commodity plots
combos <- panel |> distinct(market_name, model_commodity_label)
for (i in seq_len(nrow(combos))) {
  mkt <- combos$market_name[[i]]
  comm <- combos$model_commodity_label[[i]]
  dd <- panel |> filter(market_name == mkt, model_commodity_label == comm)
  latest_row <- dd |> arrange(period_month) |> slice_tail(n = 1)
  txt <- paste0(
    "Observed months: ", n_distinct(dd$period_month), "\n",
    "Mean price: ", round(mean(dd$price_htg, na.rm = TRUE), 2), " HTG\n",
    "Latest price: ", round(latest_row$price_htg[[1]], 2), " HTG (", format(latest_row$period_month[[1]], "%Y-%m"), ")"
  )
  p <- ggplot(dd, aes(x = period_month, y = price_htg)) +
    geom_line(linewidth = 0.8) +
    geom_point(size = 0.8) +
    annotate("label", x = min(dd$period_month, na.rm = TRUE), y = max(dd$price_htg, na.rm = TRUE), label = txt, hjust = 0, vjust = 1, size = 3) +
    labs(
      title = paste0(mkt, " — ", comm),
      x = "Month",
      y = "Median price (HTG per common unit)"
    ) +
    scale_x_date(date_breaks = "2 years", date_labels = "%Y") +
    theme_minimal(base_size = 12)
  ggsave(file.path(output_dir, "market_commodity_individual_plots", paste0(slugify(mkt), "__", slugify(comm), ".png")), p, width = 9, height = 5.2, dpi = 300)
}

# Coverage heatmap
heat_df <- coverage_summary |>
  mutate(market_name = factor(market_name, levels = sort(unique(market_name))),
         model_commodity_label = factor(model_commodity_label, levels = sort(unique(model_commodity_label))))

p_heat <- ggplot(heat_df, aes(x = model_commodity_label, y = market_name, fill = observed_months)) +
  geom_tile() +
  geom_text(aes(label = observed_months), size = 3) +
  scale_fill_gradient(low = "#f7fbff", high = "#08306b") +
  labs(
    title = "Data coverage heatmap: observed months by market and commodity",
    x = "Commodity",
    y = "Market",
    fill = "Observed\nmonths"
  ) +
  theme_minimal(base_size = 11) +
  theme(axis.text.x = element_text(angle = 45, hjust = 1))

ggsave(file.path(output_dir, "coverage_heatmap_market_commodity.png"), p_heat, width = 14, height = 6, dpi = 300)

cat("Done. Outputs saved to:\n", output_dir, "\n")
