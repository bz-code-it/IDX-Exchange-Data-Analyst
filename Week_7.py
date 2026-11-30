import pandas as pd

data = pd.read_csv('/Users/brianzhao/py/sold_residential_engineered.csv', low_memory=False)

# Checking structure of the data
print(data.shape)

# Checking flag types for key numeric fields
print(data[['invalid_ClosePrice_flag', 'invalid_LivingArea_flag', 'invalid_DaysOnMarket_flag']].dtypes)

# Filtering to only include valid records
valid_mask = ~(data['invalid_ClosePrice_flag'] |
                data['invalid_LivingArea_flag'] |
                data['invalid_DaysOnMarket_flag'])

# Checking number of valid records
print(valid_mask.sum())

# Checking number of rows the masks excludes
print((~valid_mask).sum())

# Checking how key numeric fields are distributed in the valid records
percentiles = [0.01, 0.05, 0.10, 0.25, 0.50, 0.75, 0.90, 0.95, 0.99, 0.999]
results = {}
for col in ['ClosePrice', 'LivingArea', 'DaysOnMarket']:
    results[col] = data.loc[valid_mask, col].quantile(percentiles)
table = pd.DataFrame(results)
print(table)

# IQR Bounds Function
def iqr_bounds(series):
    q1 = series.quantile(0.25)
    q3 = series.quantile(0.75)
    iqr = q3 - q1
    lower_bound = q1 - 1.5 * iqr
    upper_bound = q3 + 1.5 * iqr
    return lower_bound, upper_bound

# Applying IQR bounds function to key numeric fields and calculating share of flagged records
bounds = {}
for col in ['ClosePrice', 'LivingArea', 'DaysOnMarket']:
    s = data.loc[valid_mask, col]
    bounds[col] = iqr_bounds(s)
    lower, upper = bounds[col]
    share_flagged = ((s < lower) | (s > upper)).mean() * 100
    print(lower, upper, round(share_flagged, 2))

# Checking whether global IQR flags are real high-end sales or likely errors
cp = data.loc[valid_mask, 'ClosePrice']
flagged =  cp > bounds['ClosePrice'][1]
below_99 = cp <= cp.quantile(0.99)
share = (flagged & below_99).sum() / flagged.sum() * 100
print(round(share, 2))

# Global IQR flags
for col in ['ClosePrice', 'LivingArea', 'DaysOnMarket']:
    lower, upper = bounds[col]
    data['outlier_' + col + '_flag'] = valid_mask & ((data[col] < lower) | (data[col] > upper))
    print(data['outlier_' + col + '_flag'].sum())

# Checking what the extreme flags woulb be cutting
for col in ['ClosePrice', 'LivingArea']:
    s = data.loc[valid_mask, col]
    lower, upper = s.quantile([0.001, 0.999])
    print(col, lower, upper)
    print(s[s < lower].sort_values().tail(10))
    print((s < lower).sum(), (s > upper).sum())

# Diagnostics for choosing floor
s = data.loc[valid_mask, 'ClosePrice']
for floor in [1000, 10000, 25000, 50000]:
    print(floor, (s < floor).sum())

s = data.loc[valid_mask, 'LivingArea']
for floor in [50, 100, 150, 200, 300]:
    print(floor, (s < floor).sum())

print(data.loc[valid_mask & (data['ClosePrice'] < 70000), 'PropertySubType'].value_counts(dropna=False))
print(data.loc[valid_mask & (data['LivingArea'] < 200), 'PropertySubType'].value_counts())
print(data.loc[valid_mask & (data['ClosePrice'] < 25000), ['ClosePrice', 'ListPrice', 'PropertySubType']].head(15))

# Extreme Error flags
floors = {'ClosePrice': 10000, 'LivingArea': 100, 'DaysOnMarket': 0}
for col in ['ClosePrice', 'LivingArea', 'DaysOnMarket']:
    s = data.loc[valid_mask, col]
    upper = s.quantile(0.999)
    data['extreme_' + col + '_flag'] = valid_mask & ((data[col] < floors[col]) | (data[col] > upper))
    print(col, floors[col], upper, data['extreme_' + col + '_flag'].sum())

# Diagnostics for additional flags
s = data.loc[valid_mask, 'CloseToOriginalListRatio']
for t in [1.5, 2, 3, 5]:
    print(t, (s > t).sum())
for t in [0.2, 0.3, 0.5]:
    print(t, (s < t).sum())

print(data.loc[valid_mask & (data['CloseToOriginalListRatio'] > 5), ['ClosePrice', 'ListPrice', 'OriginalListPrice']].head(10))

# Adding flags for additional fields 
for col in ['PriceRatio', 'PricePerSqFt']:
    s = data.loc[valid_mask, col]
    low, high = s.quantile([0.001, 0.999])
    print(col, low, high)                     
    data['extreme_' + col + '_flag'] = valid_mask & ((data[col] < low) | (data[col] > high))
    print(data['extreme_' + col + '_flag'].sum())

data['extreme_CloseToOriginalListRatio_flag'] = valid_mask & ((data['CloseToOriginalListRatio'] < 0.3) | (data['CloseToOriginalListRatio'] > 3))
print(data['extreme_CloseToOriginalListRatio_flag'].sum())

data['any_ratio_ppsf_flag'] = data[['extreme_PriceRatio_flag', 'extreme_CloseToOriginalListRatio_flag', 'extreme_PricePerSqFt_flag']].any(axis=1)

# Combined flag columns and counts
data['any_outlier_flag'] = data[['outlier_ClosePrice_flag', 'outlier_LivingArea_flag', 'outlier_DaysOnMarket_flag']].any(axis=1)
data['any_extreme_flag'] = data[['extreme_ClosePrice_flag', 'extreme_LivingArea_flag', 'extreme_DaysOnMarket_flag']].any(axis=1)
data['exclude_from_analysis'] = (~valid_mask) | data['any_extreme_flag']

print(data['any_outlier_flag'].sum())
print(data['any_extreme_flag'].sum())
print(data['exclude_from_analysis'].sum())
print((data['any_extreme_flag'] & ~data['any_outlier_flag']).sum())
print((data['any_ratio_ppsf_flag'] & ~data['any_extreme_flag']).sum())

# Comparison Table
subsets = {'raw': data, 
           'valid_only': data[valid_mask], 
           'iqr_filtered': data[valid_mask & ~data['any_outlier_flag']], 
           'strict': data[~data['exclude_from_analysis']],
           'strict_ratio': data[~data['exclude_from_analysis'] & ~data['any_ratio_ppsf_flag']]}

rows = {}

for name, sub in subsets.items():
    rows[name] = {
        'rows': len(sub),
        'median_ClosePrice': sub['ClosePrice'].median(),
        'median_LivingArea': sub['LivingArea'].median(),
        'median_DaysOnMarket': sub['DaysOnMarket'].median(),
        'median_PricePerSqFt': sub['PricePerSqFt'].median(),
        'median_CloseToOriginalListRatio': sub['CloseToOriginalListRatio'].median(),
        'mean_CloseToOriginalListRatio': sub['CloseToOriginalListRatio'].mean()
    }

comparison = pd.DataFrame(rows)
print(comparison)

ratio = comparison.div(comparison['raw'], axis=0)
pct_change = (ratio - 1) * 100
print(pct_change.round(2))

# Saving a full flagged dataset and a cleaned filtered dataset
FLAGGED_OUT = '/Users/brianzhao/py/sold_residential_engineered_flagged.csv'
FILTERED_OUT = '/Users/brianzhao/py/sold_residential_engineered_filtered.csv'

data.to_csv(FLAGGED_OUT, index=False)
clean = data[~data['exclude_from_analysis']]
clean.to_csv(FILTERED_OUT, index=False)

print(data.shape, clean.shape)

#####
# Rows at each step and the percent removed: 
# 509,414 raw (full flagged dataset), 
# 509,172 after business rules, 
# 429,879 after IQR, 
# 507,842 after the strict filter (clean filtered dataset), 
# 505,281 with the ratio flags added.
#####
# Median ClosePrice: $825,000 (raw) -> $785,000 (IQR: -4.84%) -> $822,000 (strict: -0.36%)
# Median LivingArea: 1,648 sqft (raw) -> 1,574 sqft (IQR: -4.49%) -> 1,647 sqft (strict: -0.06%)
# Meidan DaysOnMarket: 19 days (raw) -> 16 days (IQR: -15.79%) -> 19 days (strict: 0.00%)
# These data suggests that the IQR filter is more aggressive in removing high-end sales, 
# while the strict filter is more conservative.
#####