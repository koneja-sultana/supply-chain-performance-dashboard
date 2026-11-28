# Rebuild the dashboard in Tableau Public (30 to 45 minutes)

I built the interactive version in Plotly (`dashboard/dashboard.html`). I have not published a Tableau workbook. Follow this guide to rebuild it yourself, then add the public link to the README.

Tableau Public (desktop, free) cannot connect to databases, so it uses the flat file `dashboard/tableau_extract.csv`. Grain: one row per order item, 172,765 rows. Cancelled/held orders are already removed. There is no personal data in the file.

## 1. Connect (3 min)

1. Open Tableau Public. Connect > Text file > `dashboard/tableau_extract.csv`.
2. Data types: `order_date` and `order_month` should show as Date. Set `order_id` and `order_item_id` to String (so they are not summed).
3. Choose Live or Extract (either works). Go to Sheet 1.

## 2. Calculated fields (5 min)

Create these with Analysis > Create Calculated Field.

| Name | Formula |
|---|---|
| Orders | `COUNTD([order_id])` |
| Total Sales | `SUM([sales])` |
| Total Profit | `SUM([profit])` |
| Margin % | `SUM([profit]) / SUM([sales])` |
| Late % | `AVG([is_late])` |
| On-time % | `1 - AVG([is_late])` |
| Avg Delay Days | `AVG([delay_days])` |
| Lead-time SD | `STDEV([real_days])` |
| Discount Band | `IF [discount_rate] = 0 THEN "0 None" ELSEIF [discount_rate] <= 0.05 THEN "1 Up to 5%" ELSEIF [discount_rate] <= 0.10 THEN "2 6-10%" ELSEIF [discount_rate] <= 0.15 THEN "3 11-15%" ELSEIF [discount_rate] <= 0.20 THEN "4 16-20%" ELSE "5 21-25%" END` |

Format: Margin %, Late %, On-time % as percentage with 1 decimal. Total Sales and Total Profit as currency, no decimals.

## 3. Sheets (15 min)

Name each sheet exactly as below.

1. **KPI Orders / KPI Sales / KPI Profit / KPI Margin / KPI On-time / KPI Delay**: six sheets. Drag the measure to Text on the Marks card. Hide the header (right-click > uncheck Show Header). Increase font size to 24, bold.
2. **Delay Heatmap**: Columns `region`, Rows `shipping_mode`. Marks: Square. Drag `Avg Delay Days` to Color and to Label. Colour: one-hue blue sequential. Sort regions by Avg Delay Days descending. Mode order: Same Day, First Class, Second Class, Standard Class (drag manually).
3. **Late Trend**: Columns `order_month` (Month, continuous), Rows `Late %`. Add a second line for the 3-month average: right-click the `Late %` pill > Add Table Calculation > Moving Calculation, Average, previous 2 values. Fix the axis from 50% to 65% and say so in the title.
4. **Category Profit**: Rows `category`, Columns `Total Profit`. Sort descending. Filter to Top 15 by Total Profit (category > Filter > Top > By field). Colour: single blue. Label values.
5. **Scheduled vs Real**: Columns `shipping_mode`, Rows `AVG(scheduled_days)` and `AVG(real_days)`. Use Measure Names / Measure Values: drag Measure Names to Color, set both measures to Bar side by side. Label values. Do not use a dual axis.

## 4. Dashboard layout (8 min)

1. New Dashboard, size Automatic (or Fixed 1300 x 1200).
2. Top row: a horizontal container with the six KPI sheets (Orders, Sales, Profit, Margin, On-time, Delay). Distribute evenly.
3. Row 2: Delay Heatmap (full width).
4. Row 3: Late Trend (left) and Scheduled vs Real (right).
5. Row 4: Category Profit (full width).
6. Title: "Supply Chain Performance Dashboard". Add a text box: "Cancelled/held orders excluded. On-time = not late (on time or early)."
7. Add a footer text box with the data credit: Constante, Silva, Pereira (2019), DataCo SMART SUPPLY CHAIN FOR BIG DATA ANALYSIS, Mendeley Data V5, DOI 10.17632/8gx2fvg2k6.5, CC BY 4.0.

## 5. Filters and actions (4 min)

- Add filters (drag onto the dashboard, show as floating or in a right-hand panel): `market`, `shipping_mode`, `order_month` (range), `department`.
- In each filter's dropdown choose "Apply to Worksheets > Selected Worksheets" and tick all sheets (KPIs included).
- Dashboard > Actions > Add Action > Filter: source Delay Heatmap, target all other sheets, run on Select. This lets a click on a mode or region filter the rest.

## 6. Publish (3 min)

File > Save to Tableau Public As... Sign in (free account), name it "Supply Chain Performance Dashboard". The browser opens on your public page. Copy the URL into the README. Before publishing, check the data: the whole extract goes online with the workbook, which is fine here (public dataset, no personal data).

## Checklist of expected numbers (no filters applied)

Use these to confirm the rebuild is right.

| Check | Expected |
|---|---|
| Orders (`COUNTD order_id`) | 62,897 |
| Total Sales | $35,214,429 (about $35.2M) |
| Total Profit | $3,806,421 (about $3.81M) |
| Margin % | 10.8% |
| On-time % | 42.7% (Late % 57.3%) |
| Avg Delay Days | 0.57 |
| Row count of extract | 172,765 |
| Late % by mode | Same Day 47.9%, First Class 100.0%, Second Class 79.8%, Standard Class 39.8% |
| Avg real days by mode | Same Day 0.48, First Class 2.00, Second Class 3.99, Standard Class 3.99 |
| Avg scheduled days by mode | 0, 1, 2, 4 |
| Lead-time SD (real days) | Same Day 0.50, First Class 0.00, Second Class 1.41, Standard Class 1.42 |
| Heatmap | Second Class row is darkest (about 2.0 days everywhere); First Class about 1.0 everywhere |
| Late % by month | lowest 55.2% (Jul 2016), highest 59.3% (Jun 2016) |
| Top category | Fishing: sales $6,637,668, profit $731,576, margin 11.0% |
| Margin by market | Africa 10.9%, Europe 10.9%, LATAM 10.9%, Pacific Asia 10.4%, USCA 11.1% |
| Margin by discount band | None 12.95%, up to 5% 11.5%, 6-10% 11.3%, 11-15% 10.3%, 16-20% 9.6%, 21-25% 9.6% |
| Categories with negative profit | 0 of 50 |

Tableau and the SQL may differ in the last decimal because of rounding.
