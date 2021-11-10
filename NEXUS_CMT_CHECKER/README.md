# nexus_cmt_checker

testing update
python code to run cmt checks
Developer:  R Siepel
Date: Aug 2021

This is a shell program used to run the checks for Nexus CMT and capture the output

The sql queries will be stored in a csv file (SQL_Checks) and read in and then processed
The output of each query will be appended together and at the end a csv file (CMT_CHecker_CR_XXX) will be written

This prototype has the CR hard coded but will be converted to be a passed in parameter.  Multiple CRs can be passed since the SQL uses as 'in' statement
The multple must be in quotes with , in between as there is no additional parsing - only replacing the parameters value

It is best to return the same columns, however it will just append if new columns are added.  This just means you will have rows with many empty columns

If no rows are found (CR is good with check), the check and gropuing are written out but you will see all other columns are empty.
If rows are found, you will get the check and grouping and then one or more rows that were bad

This will be later be incorporated into Cycle 6 Automation Tool
