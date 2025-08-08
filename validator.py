import yaml # YAML is a human-readable data serialization standard, often used for configuration files.
import pandas as pd # Pandas is a powerful data manipulation library for Python.
import pyreadstat # Pyreadstat is a library for reading and writing data files in various formats, including XPT (SAS Transport) files.
import openpyxl # Openpyxl is a library for reading and writing Excel files in Python.
import sys # Sys is a module that provides access to some variables used or maintained by the interpreter and functions that interact with the interpreter.
from typing import Dict, List, Any, Union 
# Typing module provides support for type hints, allowing for better code clarity and type checking. 
# Dict is used for dictionaries, List for lists, Any for any type, and Union for specifying multiple possible types.

# Class to validate data against rules defined in a YAML file.
# A class defines what an object is (its data) and can do (its behavior).
# If you're coming from R or SAS, think of classes as a more powerful way to group related functions and variables together.


class DataValidator:  # Class(a blueprint for creating objects) to validate data against rules defined in a YAML file.
    def __init__(self, rules_file: str): # Constructor method to initialize the class with a rules file.
        """Initialize validator with YAML rules file""" # Docstring explaining the purpose of the method
        with open(rules_file, 'r') as file: # Open the specified YAML rules file in read mode
            self.rules = yaml.safe_load(file) # Load the contents of the file using yaml.safe_load, which parses the YAML content into a Python dictionary
        
   # Method to load data from a file, either XPT (SAS Transport) or XLSX (Excel) format.
    def load_data(self, file_path: str) -> pd.DataFrame:    # load_data is the name of the method, which takes a file path as input and returns a DataFrame.
        """Load data from XPT or XLSX file"""               # Docstring explaining the purpose of the method
        if file_path.lower().endswith('.xpt'):              # Check if the file path ends with .xpt (case insensitive)
            df, meta = pyreadstat.read_xport(file_path)     # Read the XPT file using pyreadstat fn, which returns a tuple(a collection items similiar to a list but imumutable) with DataFrame and metadata
            return df                                       # Return the DataFrame containing the data from the XPT file
        elif file_path.lower().endswith(('.xlsx', '.xls')): # Check if the variable file path ends with .xlsx or .xls (case insensitive). lower method is used to make the check case insensitive. endswith is a string method that checks if the string ends with the specified suffix.
            return pd.read_excel(file_path)                 # Read the Excel file using pandas, which returns a DataFrame
        else:                                               # If the file format is not supported
            raise ValueError("Unsupported file format. Use .xpt or .xlsx files") # Raise an error indicating that the file format is not supported

    # Method to evaluate conditions defined in the YAML rules against the DataFrame.
    # This method checks if the data meets the specified conditions and returns a boolean Series indicating violations.
    def evaluate_condition(self, df: pd.DataFrame, condition: Dict) -> pd.Series: #evaluate_condition is a method that takes 2 arguments,a DataFrame which contains the data on which the conditions will be evaluated and a condition dictionary to evaluate te dataframe. Returns a Series of boolean values.
        """Evaluate a single condition against the dataframe"""
        name = condition['name']         # Extract the column name from the condition dictionary
        operator = condition['operator'] # Extract the operator from the condition dictionary
        value = condition.get('value')   # Extract the value from the condition dictionary, if it exists
        
        # Check if the column exists in the DataFrame
        if name not in df.columns:  # Check if the column specified in the condition exists in the DataFrame
            return pd.Series([False] * len(df)) # If the column does not exist, return a Series of False values (indicating no violations)
        
        column = df[name] #
        
        if operator == "exists": 
            return column.notna() 
        elif operator == "not_exists":
            return column.isna()
        elif operator == "equal_to":
            return column == value
        elif operator == "not_equal_to":
            return column != value
        elif operator == "greater_than":
            return pd.to_numeric(column, errors='coerce') > value
        elif operator == "less_than":
            return pd.to_numeric(column, errors='coerce') < value
        elif operator == "greater_than_or_equal_to":
            return pd.to_numeric(column, errors='coerce') >= value
        elif operator == "less_than_or_equal_to":
            return pd.to_numeric(column, errors='coerce') <= value
        else:
            raise ValueError(f"Unknown operator: {operator}")
    
    def evaluate_conditions(self, df: pd.DataFrame, conditions: Union[Dict, List]) -> pd.Series: # evaluate_conditions is a method that takes 2 arguments,a DataFrame which contains the data on which the conditions will be evaluated and a conditions dictionary or list to evaluate te dataframe. Returns a Series of boolean values.
        """Recursively evaluate nested conditions (all/any logic)"""
        if isinstance(conditions, dict): # Check if variable conditions is an instance of the dictionary
            if 'all' in conditions: 
                # All conditions must be true
                results = [] # Initialize an empty list to store the results of evaluating each condition.
                for condition in conditions['all']: # Iterate over each condition in the 'all' list of the conditions dictionary.
                    if isinstance(condition, dict) and ('all' in condition or 'any' in condition):
                        results.append(self.evaluate_conditions(df, condition))
                    else:
                        results.append(self.evaluate_condition(df, condition))
                
                # Combine with AND logic
                final_result = pd.Series([True] * len(df))
                for result in results:
                    final_result = final_result & result
                return final_result
            
            elif 'any' in conditions:
                # Any condition can be true
                results = []
                for condition in conditions['any']:
                    if isinstance(condition, dict) and ('all' in condition or 'any' in condition):
                        results.append(self.evaluate_conditions(df, condition))
                    else:
                        results.append(self.evaluate_condition(df, condition))
                
                # Combine with OR logic
                final_result = pd.Series([False] * len(df))
                for result in results:
                    final_result = final_result | result
                return final_result
            
            else:
                # Single condition
                return self.evaluate_condition(df, conditions)
        
        elif isinstance(conditions, list):
            # List of conditions (default to ALL)
            results = []
            for condition in conditions:
                results.append(self.evaluate_condition(df, condition))
            
            final_result = pd.Series([True] * len(df))
            for result in results:
                final_result = final_result & result
            return final_result
    
    def validate_data(self, df: pd.DataFrame) -> Dict[str, pd.DataFrame]:
        """Run all validation rules against the dataframe"""
        results = {}
        
        for rule in self.rules:
            rule_name = rule['name']
            conditions = rule['conditions']
            
            # Evaluate the rule conditions
            violations = self.evaluate_conditions(df, conditions)
            
            # Get rows that violate the rule
            violating_rows = df[violations].copy()
            violating_rows['rule_violated'] = rule_name
            
            results[rule_name] = violating_rows
            
            print(f"\nRule: {rule_name}")
            print(f"Violations found: {violations.sum()}")
            
            if violations.any():
                print("Sample violating rows:")
                print(violating_rows.head())
        
        return results
    
    def export_results(self, results: Dict[str, pd.DataFrame], output_file: str):
        """Export validation results to Excel file"""
        with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
            # Summary sheet
            summary_data = []
            for rule_name, violations_df in results.items():
                summary_data.append({
                    'Rule': rule_name,
                    'Violations': len(violations_df)
                })
            
            summary_df = pd.DataFrame(summary_data)
            summary_df.to_excel(writer, sheet_name='Summary', index=False)
            
            # Individual rule sheets
            for rule_name, violations_df in results.items():
                safe_sheet_name = rule_name[:31]  # Excel sheet name limit
                violations_df.to_excel(writer, sheet_name=safe_sheet_name, index=False)

