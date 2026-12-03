# Draft: Limitations and Conclusion (AI-drafted, rewrite in your own words; see AI_USE.md)

## 11. Limitations

1. **The gain over the naive forecast is not statistically significant.** On the test period (July 2024 to August 2026, 26 months) the model's RMSE is 0.500 against 0.521 for naive (ratio 0.96), and it is better in 18 of 26 months, but the Diebold-Mariano test gives p = 0.838. In the rolling backtest (92 months) the ratio is 0.824, but p = 0.137 (squared loss) and 0.412 (asymmetric loss). The model is not worse than naive, but we cannot prove it is better. The model also does badly in some years (for example 2025, ratio 1.57).

2. **The residuals are not perfectly clean.** The Ljung-Box test at 4 lags gives p = 0.019, so some autocorrelation remains. Adding lag 4 or using AR(4) errors cleans the residuals but forecasts worse, so we kept the simple model. Because of this, the standard errors and p-values of the plain regression may be too optimistic. GLS with AR(4) errors gives the same conclusions about which variables are significant, which makes us more comfortable, but it does not remove the problem.

3. **Non-normal errors.** The Jarque-Bera test fails (p about 0.0002). The reason is one month, June 2019 (the early presidential election). With a dummy for this month the p-value is 0.451. We did not remove this month, because it is a real event and removing it would hide a risk that can happen again.

4. **Small sample and one regime.** We have 128 monthly observations from 2016, and the estimation sample for the final model is 101 months. All results describe a floating tenge between 2016 and 2026. They should not be used for a fixed exchange rate or for a very different monetary regime. The 12-month windows used for the household calculator overlap, so there are about ten independent years, not 116 observations.

5. **Associations, not causes.** The coefficients show how the variables moved together. The mediation result (inflation affects dollarization through purchases of dollars) is a statistical decomposition, not proof of a causal channel. The revaluation coefficient close to 1 is an accounting result, not a discovery. Rate spread, inflation and Brent are not significant on their own.

6. **Data limits.** The deposit rates are averages over all household deposits, not what a particular bank offers. Households' dollar purchases come from exchange-office data. Outliers were cleaned with a 3xIQR rule and one pass of interpolation, which changes some values; households' purchases were left uncleaned on purpose because this version had the lowest validation error. The 2022-2024 validation period overlaps the months of the rolling backtest, so the backtest is not fully independent of model choice.

7. **No method forecasts the exchange rate.** Drift and AR(1) forecasts of the 12-month USD/KZT change were worse than naive (RMSE ratios 1.29 to 2.53). This is why the calculator uses scenarios and not a prediction. The calculator does not include bank spreads, taxes, or deposit-insurance limits, and the result that the tenge deposit won in 69% of months describes a period of high rates, not a promise for the future.

8. **Not financial advice.** The tool is educational. It supports a decision but does not make it.

## 12. Conclusion

We built a forecasting tool for the monthly dollarization of household deposits and a deposit calculator for households. The final model explains the monthly change in dollarization by the previous level, the revaluation effect of the exchange rate (coefficient about 1, as accounting says), and households' dollar purchases of the previous month. Inflation affects dollarization only indirectly, through purchases.

On honest out-of-sample tests the model is slightly more accurate than the naive forecast (RMSE ratio 0.96 on the test period and 0.82 in the rolling backtest), but the difference is not statistically significant, and we say so. We also found that no simple method forecasts the USD/KZT rate better than "no change". For this reason the household calculator does not predict the rate. It shows the break-even depreciation (13.6% now) and what each deposit pays under several scenarios. For a household whose goal is tenge, the tenge deposit paid more in 69% of the past 12-month windows.

For the treasury the tool gives a simple traffic light that separates a normal rise caused by depreciation from a real shift to buying dollars. In the 12-month scenarios dollarization stays between about 15.9% and 19.8%, and even a one-month tenge shock of 17.6% triggers amber, not red.

The main value of the project is not that the model beats the benchmark, but that every number can be traced and re-computed (one command, an evidence ledger, 90 tests), and that its weak points are stated. For the final stage the next steps are to confirm the decision and its threshold, refresh the data, and test the forecasts on new months.
