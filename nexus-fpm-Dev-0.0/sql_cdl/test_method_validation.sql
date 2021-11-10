-- PURPOSE: List of test methods that are associated with validation documents.
-- CUSTOMER: Ashley Crumholt from Acenture.  Part of the NEXUS Project

-- Test Methods
SELECT
	tm.NAME
	,tm.REVISION
	,tm.STATE
	,tm.DESCRIPTION
	,tm.TITLE
FROM WMW.GBL_PLM.TTESTMETHOD_L tm
ORDER BY tm.NAME, tm.REVISION
;

-- Count of Test Methods by State
SELECT
	tm.STATE, COUNT(DISTINCT NAME)
FROM WMW.GBL_PLM.TTESTMETHOD_L tm
GROUP BY tm.STATE
;

