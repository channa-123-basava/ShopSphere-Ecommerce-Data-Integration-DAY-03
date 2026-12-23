"""Check IDs within each source. Row numbers include the CSV header."""
def repeated_keys(source, df, key):
    repeated = df[df.duplicated(key,keep=False)]
    for value, group in repeated.groupby(key,sort=False):
        kind='Exact repeat' if len(group.drop_duplicates())==1 else 'Conflicting key'
        yield [source,key,value,kind,len(group),', '.join(str(i+2) for i in group.index)]
