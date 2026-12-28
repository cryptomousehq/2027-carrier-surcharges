# 2027 Carrier Surcharges

**Direct answer:** UPS, FedEx, and USPS headline 2027 increases are **5.9%**, effective December 21, 2026 (UPS), January 4, 2027 (FedEx), and January 17, 2027 (USPS). Residential surcharges rose faster: UPS Ground Residential by 9.2% and FedEx Ground Residential by 7.0%. This dataset and calculator let online operators compare blended parcel costs for 2026 and 2027.

**[Open the interactive Carrier Surcharge Sheet](https://crypto-mouse.com/carrier-surcharge-sheet/)** · **[All free CryptoMouse tools](https://crypto-mouse.com/free-tools/)**

Data verified December 24, 2026. US dollar amounts are retail/list rates per parcel unless noted.

| Surcharge | 2026 | 2027 | Change | Effective |
|---|---:|---:|---:|---|
| UPS Ground Residential | $6.50 | $7.10 | +9.2% | 2026-12-21 |
| UPS Ground Residential DAS | $6.55 | $7.15 | +9.2% | 2026-12-21 |
| UPS Ground Residential Extended DAS | $8.85 | $9.65 | +9.0% | 2026-12-21 |
| UPS Additional Handling – Weight (Z2 / Z7+) | $46.50 / $58.75 | $50.50 / $63.75 | +8.6% / +8.5% | 2026-12-21 |
| FedEx Ground Residential | $6.45 | $6.90 | +7.0% | 2027-01-04 |
| FedEx Ground Residential DAS | $6.60 | $7.00 | +6.1% | 2027-01-04 |
| FedEx Extended Residential DAS | $8.80 | $9.60 | +9.1% | 2027-01-04 |
| FedEx Additional Handling – Dimension minimum billable weight | 40 lbs | 50 lbs | +25.0% | 2027-01-18 |
| USPS domestic fuel surcharge | 8.0% temporary | 11.0% permanent | +300 bps | 2027-01-17 |

DAS = Delivery Area Surcharge. FedEx also lists a $25 Paper Document Fee and a $5 Paper Air Waybill Fee from January 18, 2027. USPS's 11% fuel surcharge (8% + 3%) is to be reevaluated in July 2027.

## Data

- `data/surcharges.csv` and `data/surcharges.json`: rates, thresholds, effective dates, and source URLs. `basis` is `published` or `calculator_default`. Empty CSV cells and JSON `null` mean no value is recorded.
- `data/calculator.csv` and `data/calculator.json`: which rates each carrier uses and the default parcel profile.
- `data/sources.csv` and `data/sources.json`: primary sources.

## Usage

Python 3.9 or later. No dependencies.

```bash
python3 formulas.py
python3 formulas.py --carrier fedex --base 12 --parcels 1000 --residential 90 --fuel 25
python3 formulas.py --carrier usps --json
python3 -m unittest -v
```

```python
from formulas import calculate, fedex_dimension_billable_weight

result = calculate("ups", base=9.50, monthly_parcels=400)
print(result["cost_2027"], result["annual_margin_hit"])

# Negotiated rate (illustrative value)
calculate("ups", overrides={"ups_residential": {"value_2027": 5.00}})

# Only for a FedEx package that triggers Additional Handling – Dimension
fedex_dimension_billable_weight(5, "2027-01-18")  # 50
```

## Formula

```text
2026 subtotal = base + residential% × residential_2026 + DAS% × DAS_2026
                + extended DAS% × extended_DAS_2026 + handling% × handling_2026
2026 cost     = 2026 subtotal × (1 + 2026 fuel)
2027 subtotal = base × (1 + 5.9%) + the same weighted surcharges at 2027 rates
2027 cost     = 2027 subtotal × (1 + 2027 fuel)

increase      = 2027 cost − 2026 cost
monthly hit   = increase × monthly parcels
annual hit    = increase × monthly parcels × 12
shipping %    = 2027 cost / average order value
```

- Each share is an independent percentage of parcels, clamped to 0–100%. Shares do not need to add up to 100%.
- Fuel applies to both base rates and surcharges. For UPS and FedEx, changing the fuel input changes both years. For USPS, 2026 fuel stays at 8%.
- FedEx fuel defaults to 28.25%, the Ground / Home Delivery rate for December 21–27, 2026 (28.50% for air/other). UPS fuel defaults to 28.50%.
- Additional Handling defaults: UPS $33.25 → $36.25 (Dimensions, zones 3–4); FedEx $33.00 → $36.00 (a calculator default, not a single published rate). USPS residential, DAS, and Additional Handling values are modeled as zero.
- The blended calculation always compares 2026 with 2027. It does not check the shipping date or include the FedEx minimum-weight change or paper fees.
- Defaults: $9.50 base, 400 parcels/month, $65 average order value, 85% residential, 25% DAS, 8% extended DAS, 5% Additional Handling.

## What this signals

The 5.9% headline understates the change for residential parcels. UPS and FedEx residential and extended DAS charges rose 7.0%–9.2%, and fuel applies on top of both base rates and surcharges. With the default parcel profile, blended cost rises 7.5% for UPS, 6.6% for FedEx, and 8.8% for USPS. For UPS at 400 parcels a month, that is $8,848 a year. Online operators offering flat or free shipping should reprice from their own parcel mix and check bulky FedEx packages against the 50 lb minimum starting January 18, 2027.

## Primary sources

- [UPS 2027 Revised Value-Added Services & Other Charges PDF](https://assets.ups.com/adobe/assets/urn%3Aaaid%3Aaem%3A1ef72ab1-a7b1-49b9-b295-a1a8d376e78a/original/as/preview-changes-package-value-added-services-other-charges.pdf)
- [FedEx Shipping Rate Changes](https://www.fedex.com/en-us/shipping/rate-changes.html)
- [FedEx 2027 Surcharge and Fee Changes PDF](https://www.fedex.com/content/dam/fedex/us-united-states/services/surcharge_and_fee_changes_2027.pdf)
- [FedEx Weekly Fuel Surcharge Changes](https://www.fedex.com/en-us/shipping/fuel-surcharge.html)
- [USPS Newsroom — 2027 Shipping Price Adjustments](https://about.usps.com/newsroom/national-releases/2026/1112-usps-recommends-shipping-price-adjustments-for-2027.htm)

## Related tools

- [Real Margin Calculator](https://crypto-mouse.com/real-margin-calculator/)
- [Returns Triage Kit](https://crypto-mouse.com/returns-triage-kit/)
- [Platform Fee Teardown](https://crypto-mouse.com/platform-fee-teardown/)
- [All free tools](https://crypto-mouse.com/free-tools/)

Educational model based on published carrier rates as of December 24, 2026. Negotiated contracts, zone mixes, and weekly fuel rates vary. Not financial or legal advice. Not affiliated with UPS, FedEx, or USPS.

License: [MIT](LICENSE), Copyright 2026 CryptoMouse. Carrier documents remain the property of their publishers.

**CryptoMouse — Tools and playbooks for online operators.**
