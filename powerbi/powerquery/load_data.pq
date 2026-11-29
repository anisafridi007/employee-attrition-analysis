// ============================================================================
// Power Query (M) Data Ingestion Scripts for Power BI Desktop
// Option A: Direct PostgreSQL connection to v_employees_enriched view
// Option B: Local processed CSV connection (data/processed/*.csv)
// ============================================================================

// --- Query 1: employees_enriched (CSV Source) -------------------------------
let
    // Update ProjectRootPath to your local clone directory
    ProjectRootPath = "C:\Users\anisa\.gemini\antigravity\scratch\employee-attrition-analysis",
    Source = Csv.Document(
        File.Contents(ProjectRootPath & "\data\processed\employees_enriched.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.None]
    ),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    TypedColumns = Table.TransformColumnTypes(
        PromotedHeaders,
        {
            {"EmployeeNumber", Int64.Type},
            {"Age", Int64.Type},
            {"Attrition", type text},
            {"AttritionFlag", Int64.Type},
            {"BusinessTravel", type text},
            {"DailyRate", Int64.Type},
            {"Department", type text},
            {"DistanceFromHome", Int64.Type},
            {"Education", Int64.Type},
            {"EducationField", type text},
            {"EnvironmentSatisfaction", Int64.Type},
            {"Gender", type text},
            {"HourlyRate", Int64.Type},
            {"JobInvolvement", Int64.Type},
            {"JobLevel", Int64.Type},
            {"JobRole", type text},
            {"JobSatisfaction", Int64.Type},
            {"MaritalStatus", type text},
            {"MonthlyIncome", Int64.Type},
            {"AnnualIncome", Int64.Type},
            {"MonthlyRate", Int64.Type},
            {"NumCompaniesWorked", Int64.Type},
            {"OverTime", type text},
            {"OverTimeFlag", Int64.Type},
            {"PercentSalaryHike", Int64.Type},
            {"PerformanceRating", Int64.Type},
            {"RelationshipSatisfaction", Int64.Type},
            {"StockOptionLevel", Int64.Type},
            {"TotalWorkingYears", Int64.Type},
            {"TrainingTimesLastYear", Int64.Type},
            {"WorkLifeBalance", Int64.Type},
            {"YearsAtCompany", Int64.Type},
            {"YearsInCurrentRole", Int64.Type},
            {"YearsSinceLastPromotion", Int64.Type},
            {"YearsWithCurrManager", Int64.Type},
            {"IncomeQuartile", type text},
            {"IncomeQuartileNum", Int64.Type},
            {"AgeBand", type text},
            {"TenureBand", type text},
            {"AvgSatisfactionScore", type number},
            {"AttritionProb", type number},
            {"PredictedLeaver", type logical},
            {"RiskTier", type text},
            {"ModelVersion", type text}
        }
    )
in
    TypedColumns


// --- Query 2: employees_enriched_postgres (PostgreSQL Source) ---------------
/*
let
    Source = PostgreSQL.Database("localhost:5432", "hr_analytics"),
    PublicView = Source{[Schema = "public", Item = "v_employees_enriched"]}[Data]
in
    PublicView
*/


// --- Query 3: retention_policy_impact (CSV Source) --------------------------
/*
let
    ProjectRootPath = "C:\Users\anisa\.gemini\antigravity\scratch\employee-attrition-analysis",
    Source = Csv.Document(
        File.Contents(ProjectRootPath & "\data\processed\retention_policy_impact.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.None]
    ),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    TypedColumns = Table.TransformColumnTypes(
        PromotedHeaders,
        {
            {"InterventionSegment", type text},
            {"total_employees", Int64.Type},
            {"active_employees", Int64.Type},
            {"historical_leavers", Int64.Type},
            {"historical_attrition_pct", type number},
            {"active_high_or_critical", Int64.Type},
            {"avg_monthly_income", Int64.Type},
            {"replacement_cost_per_exit_usd", Int64.Type},
            {"baseline_expected_active_exits", type number},
            {"projected_avoided_exits", type number},
            {"projected_gross_savings_usd", Int64.Type}
        }
    )
in
    TypedColumns
*/
