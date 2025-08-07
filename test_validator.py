import pandas as pd                  # Imports the pandas library and gives it the alias pd. Pandas is a powerful data manipulation library for Python
from validator import DataValidator  # Imports the DataValidator class from file called validator.py

# Create sample data
data = {
    'USUBJID': ['SUBJ001', 'SUBJ002', None],
    'AGE': [25, 30, -5],
    'AESER': ['N', 'Y', 'N'],
    'AESEV': ['MILD', 'SEVERE', 'MILD']
}

df = pd.DataFrame(data)                      # Create a DataFrame from the sample data
df.to_excel('sample_data.xlsx', index=False) # Save the DataFrame to an Excel file. false means do not write row indices to the file

# Run validation
validator = DataValidator('rules.yaml')                # DataValidator is a class that validates data based on rules defined in a YAML file.Initialize the DataValidator with a YAML rules file. 
df = validator.load_data('sample_data.xlsx')           # Load the data from the Excel file
results = validator.validate_data(df)                  # Validate the data against the rules
validator.export_results(results, 'test_results.xlsx') # Export the validation results to an Excel file

