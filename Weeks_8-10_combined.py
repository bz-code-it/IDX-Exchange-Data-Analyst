import pandas as pd

folder = '/Users/brianzhao/py/'

sold = pd.read_csv(folder + 'tableau_sold.csv', parse_dates=['CloseDate'], dtype={'PostalCode': str}, low_memory=False)

listings = pd.read_csv(folder + 'listing_residential_with_rates.csv', dtype={'PostalCode': str}, low_memory=False)

print(sold.shape, listings.shape)

# Duplicate Analysis
col = ['ListingKey', 'ListingContractDate', 'City', 'CountyOrParish', 'PostalCode', 'PropertySubType']
for c in col:
    if c in listings.columns:
        print('column ' + c + ' exists in listings datasets')

listings = listings[col].copy()

listings['ListingContractDate'] = pd.to_datetime(listings['ListingContractDate'], errors='coerce')

print(listings['ListingContractDate'].dtypes)
print(listings['ListingContractDate'].isnull().sum())

print(listings['ListingContractDate'].min(), listings['ListingContractDate'].max())

print('Duplicate ListingKey rows: ', listings['ListingKey'].duplicated().sum())
print('Duplicate rows:', listings.duplicated().sum())

dup_keys = listings[listings['ListingKey'].duplicated(keep=False)]
diff = dup_keys.groupby('ListingKey')[['ListingContractDate', 'City', 'CountyOrParish', 'PostalCode', 'PropertySubType']].nunique()
date_diff = diff['ListingContractDate'] > 1
attribute_diff = (diff[['City', 'CountyOrParish', 'PostalCode', 'PropertySubType']] > 1).any(axis=1)

print('Keys with different ListingContractDate:', date_diff.sum())
print('Keys with same date but different attributes:', ((~date_diff) & attribute_diff).sum())
print('Keys with same date and attributes:', ((~date_diff )& (~attribute_diff)).sum())
print(dup_keys.sort_values('ListingKey').head(10))

print('Missing ListingKey values:', listings['ListingKey'].isnull().sum())

print('Repeated-key group sizes:')
print(dup_keys.groupby('ListingKey').size().value_counts().sort_index())

key_date_counts = listings.groupby(
    ['ListingKey', 'ListingContractDate']
).size()

print('Repeated ListingKey + date combinations:', (key_date_counts > 1).sum())
print('Rows in repeated combinations:', key_date_counts[key_date_counts > 1].sum())

# Prepare Listing Records
listings['RecordType'] = 'Listing'
listings['EventDate'] = listings['ListingContractDate']
listings['exclude_from_analysis'] = False
listings['any_ratio_ppsf_flag'] = False

print(listings.shape)
print(listings[['RecordType', 'EventDate', 'exclude_from_analysis', 'any_ratio_ppsf_flag']].dtypes)
print(listings['RecordType'].value_counts())
print(listings['EventDate'].isnull().sum())

# Prepare Sold Records
sold['RecordType'] = 'Sold'
sold['EventDate'] = sold['CloseDate']

print(sold.shape)
print(sold['RecordType'].value_counts())
print(sold['EventDate'].dtype)
print(sold['EventDate'].isnull().sum())

# Office Display Name
mapping = (sold.groupby('OfficeClean')['ListOfficeName'].apply(lambda x: x.value_counts().idxmax()))
sold['OfficeDisplay'] = sold['OfficeClean'].map(mapping)

print('Unique OfficeClean values:', sold['OfficeClean'].nunique())
print('Missing OfficeDisplay:', sold['OfficeDisplay'].isnull().sum())

print(sold[['OfficeClean', 'OfficeDisplay']].drop_duplicates().head(10))

# Concatenate Sold and Listing Records
combined = pd.concat([sold, listings], ignore_index=True)

print(combined.shape)
print(combined['RecordType'].value_counts())
print(combined.groupby('RecordType')['EventDate'].agg(['min', 'max']))
print(combined[['exclude_from_analysis', 'any_ratio_ppsf_flag']].dtypes)

print(combined.columns.tolist())

# Save dataset for Tableau
competitive_data = combined.copy()
competitive_data.to_csv(folder + 'tableau_combined.csv', index=False)

market_data = combined.drop(columns=['ListAgentFullName', 'ListOfficeName', 'OfficeClean', 'OfficeDisplay', 'ListingKey']).copy()
market_data.to_csv(folder + 'tableau_market.csv', index=False)

print(competitive_data.shape, market_data.shape)
print(market_data.columns.tolist())