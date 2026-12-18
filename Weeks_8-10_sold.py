import pandas as pd

folder = '/Users/brianzhao/py/'

# Load flagged dataset
# PostalCode is read as string to preserve leading zeros
data = pd.read_csv(folder + 'sold_residential_engineered_flagged.csv',
                 dtype={'PostalCode': str},
                 parse_dates=['CloseDate'],
                 low_memory=False)
print('Loaded:', data.shape)

# Keep only the columns Tableau needs
keep = [
    'ListingKey', 'CloseDate', 'ClosePrice', 'ListPrice', 'OriginalListPrice',
    'DaysOnMarket', 'PriceRatio', 'CloseToOriginalListRatio',
    'PricePerSqFt', 'LivingArea',
    'City', 'CountyOrParish', 'PostalCode', 'PropertySubType',
    'ListOfficeName', 'ListAgentFullName',
    'exclude_from_analysis', 'any_ratio_ppsf_flag'
]
tableau = data[keep].copy()  

# Office name clean-up for the office rankings
# Lowercase and trimmed version for grouping; the original name stays as the display name
tableau['OfficeClean'] = tableau['ListOfficeName'].str.strip().str.lower()
print('Unique office names (raw vs clean):',
      tableau['ListOfficeName'].nunique(), tableau['OfficeClean'].nunique())

# Sanity checks before saving
print('Duplicate ListingKey rows:', tableau['ListingKey'].duplicated().sum())
print('Null CloseDate:', tableau['CloseDate'].isnull().sum())
print('Rows excluded from analysis:', tableau['exclude_from_analysis'].sum())
print('Date range:', tableau['CloseDate'].min(), 'to', tableau['CloseDate'].max())

# Remove exact duplicate rows
before = len(tableau)
tableau = tableau.drop_duplicates()
print('Removed exact duplicates:', before - len(tableau))

# Rows that share a ListingKey but differ in CloseDate/ClosePrice are kept
print('ListingKeys still repeated:', tableau['ListingKey'].duplicated().sum())

# Save dataset.
tableau.to_csv(folder + 'tableau_sold.csv', index=False)
print('Saved:', tableau.shape)