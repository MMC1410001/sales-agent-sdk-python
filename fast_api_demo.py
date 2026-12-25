from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
import google.generativeai as genai
import json
import os
from dotenv import load_dotenv
from datetime import datetime
import requests
from fastapi.security import APIKeyHeader
from starlette.status import HTTP_403_FORBIDDEN


load_dotenv()

API_KEY = os.getenv("API_KEY")  # Replace with a strong, random key.  Consider using a more secure method to store this!
API_KEY_NAME = os.getenv("API_KEY_NAME")  # The name of the header to use for the API key

api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=True)

async def get_api_key(api_key_header: str = Depends(api_key_header)):
    if api_key_header == API_KEY:
        return api_key_header
    else:
        raise HTTPException(status_code=HTTP_403_FORBIDDEN, detail="Invalid API Key")


erp_api_key= os.getenv("ERP_API_KEY")
erp_api_secret= os.getenv("ERP_API_SECRET")

app = FastAPI()

# Load Gemini API key from environment variables
gemini_api_key = os.getenv("GEMINI_API_KEY")
if not gemini_api_key:
    raise ValueError("GEMINI_API_KEY environment variable not set")

genai.configure(api_key=gemini_api_key)

doctor_sentiment_analysis = """Identify and summarize the doctor's sentiment towards the pharma company, its products, or the industry in general. Capture both explicit and implicit sentiments, and categorize them accordingly. Ensure the output is structured in a tabular format with the columns: Doctor Sentiment, Reason, and Context. With no additional text before or after the table.  Summarize the reason concisely. The response must be in english

Output Format:

| Doctor Sentiment | Reason                          | Context                        |
|-----------------|---------------------------------|--------------------------------|
| [Positive/Neutral/Negative] | [Brief explanation],  max 15 words | [Mentioned product, service, or issue],  max 15 words |"""


location_based_performance = """Identify and summarize any mentions of location, city, or region in the transcript. If the pharma company's performance in that region is mentioned, include an appropriate tag. Additionally, note any relevant observations on market demand or competition. Ensure the output is structured in a tabular format with the columns: Region, Performance, and Observations.With no additional text before or after the table. Summarize observations in a few words.The response must be in english

Output Format:

| Region    | Performance | Observations                         |
|-----------|------------|--------------------------------------|
| [Region]  | [Good/Neutral/Poor] | [Brief insights],  max 15 words  |"""

competitor_performance_analysis = """Identify any mentions of competing pharma companies in the transcript. Note which company is performing better or is being preferred in a specific region or by the doctor. Ensure the output is structured in a tabular format with the columns: Competitor Mentioned, Region, and Competitive Edge.  With no additional text before or after the table. Summarize the competitive edge in a few words.The response must be in english

Output Format:

| Competitor Mentioned | Region         | Competitive Edge                          |
|----------------------|---------------|-------------------------------------------|
| [Company Name]      | [Region]       | [Brief reason for preference],  max 15 words  |"""


hardware_equipment_in_clinic = """Extract any mentions of new digital or hardware equipment observed in the clinic. Note what was installed or being used and its relevance to medical practice. Ensure the output is structured in a tabular format with the columns: New Equipment, Purpose, and Competitor. With no additional text before or after the table. Summarize the purpose concisely.The response must be in english

Output Format:

| New Equipment     | Purpose                     | Competitor       |
|------------------|----------------------------|------------------|
| [Equipment name] | [Short description],  max 15 words     | [Competitor Name] |"""


old_equipment_needing_replacement = """Identify any mentions of outdated or old equipment in the clinic that may require replacement. Provide a recommendation if available. Ensure the output is structured in a tabular format with the columns: Old Equipment Noticed and Condition.  With no additional text before or after the table. Summarize the condition concisely.The response must be in english

Output Format:

| Old Equipment Noticed | Condition                      |
|----------------------|--------------------------------|
| [Equipment name]     | [Functional/Outdated/Needs Replacement] |"""


educational_materials_used_by_doctor = """Extract details on the type of educational materials used by the doctor (e.g., brochures, online courses, training manuals). If a specific name is mentioned, include it; otherwise, omit that field. Ensure the output is structured in a tabular format with the columns: Education Material Type and Specific Name.  With no additional text before or after the table. Summarize concisely.The response must be in english

Output Format:

| Education Material Type | Specific Name          |
|------------------------|------------------------|
| [Brochure/Manual/Online Course, etc.] | [Name] |"""

research_journals_subscribed_to = """List the medical journals the doctor is subscribed to or follows for research papers. If any pharmaceutical companies are mentioned as publishers of these papers, include them. If no specific journals or companies are mentioned, omit the respective field. Ensure the output is structured in a tabular format with the columns: Journals Subscribed and Published by Pharma Companies.  With no additional text before or after the table.The response must be in english

Output Format:

| Journals Subscribed     | Published by Pharma Companies |
|------------------------|--------------------------------|
| [Journal names]        | [Company names]               |"""


conferences_attended_by_doctor = """Identify and summarize any mentions of conferences the doctor has attended or plans to attend. If a specific conference is not mentioned, provide a general note on their conference participation. Ensure the output is structured in a tabular format with the columns: Conference Name and Frequency of Attendance. With no additional text before or after the table.The response must be in english

Output Format:

| Conference Name        | Frequency of Attendance       |
|------------------------|-------------------------------|
| [Conference name]      | [Regular/Occasional/First Time] |
"""


most_discussed_medicine_or_product = """Identify which medicine or product generated the most interest during the conversation. Note if the doctor had a positive or neutral response toward it. Ensure the output is structured in a tabular format with the columns: Product Name and Interest Level. With no additional text before or after the table.The response must be in english

Output Format:

| Product Name          | Interest Level  |
|----------------------|----------------|
| [Product Name]      | [High/Moderate/Low] |
"""


digital_tools_software_in_use = """Extract any mentions of digital tools, software, or applications used by the doctor or clinic. Note their purpose and whether they are proprietary or third-party solutions. Ensure the output is structured in a tabular format with the columns: Tool/Software Name, Purpose, and Observations.  With no additional text before or after the table.The response must be in english

Output Format:

| Tool/Software Name   | Purpose                  | Observations                        |
|----------------------|-------------------------|-------------------------------------|
| [Name]              | [EHR/Telemedicine/Patient Management, etc.],  max 15 words | [Ease of use, adoption level, any noted gaps],  max 15 words |
"""


local_healthcare_infrastructure_observations = """Identify and summarize any observations about the local healthcare infrastructure (e.g., availability of hospitals, pharmacies, diagnostic centers, accessibility issues, medical supply chain efficiency). Ensure the output is structured in a tabular format with the columns: Infrastructure Observed, Condition, and Challenges.  With no additional text before or after the table.The response must be in english

Output Format:

| Infrastructure Observed | Condition          | Challenges                    |
|-------------------------|--------------------|-------------------------------|
| [Hospitals, Pharmacies, Labs, etc.] | [Well-Developed/Average/Lacking] | [Short description],  max 15 words         |
"""


emerging_treatment_patterns = """Extract insights on emerging treatment preferences or shifts in prescribing habits. Identify any specific drugs, therapies, or new approaches being discussed. Ensure the output is structured in a tabular format with the columns: Treatment Trend, Medications Mentioned, and Doctor's Sentiment.  With no additional text before or after the table.The response must be in english

Output Format:

| Treatment Trend                    | Medications Mentioned      | Doctor's Sentiment |
|-------------------------------------|----------------------------|--------------------|
| [E.g., Preference for biologics, increase in telemedicine consultations] | [Drug names]              | [Positive/Neutral/Skeptical] |
"""


unmet_needs_gaps_identified = """Identify any unmet medical needs or gaps in patient care, treatment options, or product availability as mentioned by the doctor. Note if any specific product or solution could address these gaps. Ensure the output is structured in a tabular format with the columns: Unmet Need/Gaps and Potential Solutions.  With no additional text before or after the table.The response must be in english

Output Format:

| Unmet Need/Gaps                                | Potential Solutions             |
|------------------------------------------------|---------------------------------|
| [E.g., Lack of access to a specific drug, need for affordable alternatives],  max 15 words | [E.g., Generic alternatives, better distribution],  max 15 words|
"""

need_to_bring_goodies_gifts_for_doctors = """Identify if the transcript mentions a preference or expectation for promotional materials, samples, or gifts for a specific doctor or clinic. Note any preferences expressed by the doctor. Ensure the output is structured in a tabular format with the columns: Doctor/Clinic Mentioned, Type of Goodies/Gifts Expected, and Reason.  With no additional text before or after the table.The response must be in english

Output Format:

| Doctor/Clinic Mentioned  | Type of Goodies/Gifts Expected | Reason                              |
|--------------------------|-------------------------------|-------------------------------------|
| [Name]                   | [Samples, Educational Material, Branded Items] | [E.g., Doctor prefers patient education kits],  max 15 words |
"""


price_sensitivity_feedback = """Extract any mentions of price-related concerns regarding medicines, treatments, or medical devices. Identify if the doctor or clinic has expressed concerns about affordability, patient reluctance due to cost, or the need for cheaper alternatives. Ensure the output is structured in a tabular format with the columns: Product/Service Mentioned, Price Sensitivity Level, Doctor's Feedback, and Suggested Solutions.  With no additional text before or after the table.The response must be in english

Output Format:

| Product/Service Mentioned | Price Sensitivity Level | Doctor's Feedback                          | Suggested Solutions             |
|---------------------------|-------------------------|--------------------------------------------|---------------------------------|
| [Medicine/Device Name]     | [High/Moderate/Low]     | [E.g., "Patients are switching to generics due to high costs."],  max 15 words | [E.g., Discounts, alternative pricing models],  max 15 words|
"""

patient_volume_trends = """Extract insights on patient footfall trends. Identify whether the doctor has observed an increase, decrease, or stable patient volume. If a change is noted, extract possible reasons (e.g., seasonal factors, economic issues, pandemics, or new competition). Ensure the output is structured in a tabular format with the columns: Patient Volume Trend, Reason for Change, and Specialty Impacted.  With no additional text before or after the table.The response must be in english

Output Format:

| Patient Volume Trend | Reason for Change            | Specialty Impacted      |
|----------------------|------------------------------|-------------------------|
| [Increasing/Decreasing/Stable] | [E.g., "More seasonal flu cases", "Economic downturn", "New clinic nearby"],  max 15 words | [E.g., Cardiology, Pediatrics, General Medicine] |
"""


disease_prevelance_changes = """Identify any mentions of changing disease patterns in the doctor's practice. Extract whether any specific conditions are increasing or decreasing in frequency and possible contributing factors (e.g., lifestyle changes, outbreaks, new treatments). Ensure the output is structured in a tabular format with the columns: Disease/Condition Noted, Preacmeai Change, and Possible Reasons.  With no additional text before or after the table.The response must be in english

Output Format:

| Disease/Condition Noted | Preacmeai Change    | Possible Reasons                          |
|-------------------------|----------------------|-------------------------------------------|
| [E.g., Diabetes, Hypertension] | [Increasing/Decreasing/Stable] | [E.g., "More sedentary lifestyles", "New vaccination program", "Seasonal outbreak"] ,  max 15 words|
"""


treatment_protocol_changes = """Extract any mentions of modifications in standard treatment approaches. Identify if doctors are switching medications, changing dosage guidelines, adopting new therapies, or discontinuing older treatments. Ensure the output is structured in a tabular format with the columns: Treatment Change Noted, Reason for Change, and Impact on Pharma Business.  With no additional text before or after the table. The response must be in english

Output Format:

| Treatment Change Noted                                | Reason for Change                          | Impact on Pharma Business                      |
|-------------------------------------------------------|--------------------------------------------|------------------------------------------------|
| [E.g., "Switching from Drug A to Drug B for better efficacy"] | [E.g., "Better patient outcomes", "Regulatory update", "New clinical guidelines", max 15 words] | [E.g., "Shift in preference may reduce sales of Drug A"] , max 15 words|
"""


product_sentiment_analysis = """Identify and summarize the sentiment towards the company's products and competitor products. Capture both explicit and implicit sentiments, and categorize them accordingly. If no specific sentiment, reason, or context is mentioned, omit the respective field from the output. Ensure the output is structured in a tabular format with the columns: Product Name, Sentiment Score, Category, and Additional Note.  With no additional text before or after the table.The response must be in english

Output Format:

| Product Name      | Sentiment Score | Category    | Additional Note                                    |
|-------------------|-----------------|-------------|---------------------------------------------------|
| [Product name]    | [Quantitative value] | [Competitor/Company] | [Brief explanation of what they liked or disliked,  max 15 words] |
"""

class TranscriptRequest(BaseModel):
    transcript: str

def classify_relevant_prompts(transcript: str) -> dict:
    model = genai.GenerativeModel("gemini-1.5-flash")
    classify_prompts = """ Analyze the given transcript in detail and evaluate which of the following parameters apply based on the context. Identify only the parameters that provide real-time market signals. Extract actionable insights that help business heads understand market trends, competition, and emerging needs.

    Evaluate the transcript based on the following parameters:

        doctor_sentiment_analysis
        location_based_performance
        competitor_performance_analysis
        hardware_equipment_in_clinic
        old_equipment_needing_replacement
        educational_materials_used_by_doctor
        research_journals_subscribed_to
        conferences_attended_by_doctor
        most_discussed_medicine_or_product
        digital_tools_software_in_use
        local_healthcare_infrastructure_observations
        emerging_treatment_patterns
        unmet_needs_gaps_identified
        need_to_bring_goodies_gifts_for_doctors
        price_sensitivity_feedback
        patient_volume_trends
        disease_preacmeai_changes
        treatment_protocol_changes
        product_sentiment_analysis

    Return only a dictionary where the keys are formatted in title case and the values are in snake_case. Do not include any additional text or explanations.

    Example Output Format:
    {
    "Doctor Sentiment Analysis": "doctor_sentiment_analysis",
    "Most Discussed Medicine/Product": "most_discussed_medicine_or_product",
    "Unmet Needs/Gaps Identified": "unmet_needs_gaps_identified",
    "Research Journals Subscribed To": "research_journals_subscribed_to"
    }

    Only include parameters that are supported by the context of the transcript.
    """

    try:
        response = model.generate_content(f"{classify_prompts}\n\nTranscript: {transcript}")
        output = response.candidates[0].content.parts[0].text.strip()
        # Remove markdown formatting if present
        output = output.replace("```json", "").replace("```", "").strip()
        print("Classification output:", output)  # For debugging
        return json.loads(output)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Classification failed: {str(e)}")


def generate_prompt_response(transcript: str, prompt_key: str) -> str:
    prompt_map = {
        "doctor_sentiment_analysis": doctor_sentiment_analysis,
        "location_based_performance": location_based_performance,
        "competitor_performance_analysis": competitor_performance_analysis,
        "hardware_equipment_in_clinic": hardware_equipment_in_clinic,
        "old_equipment_needing_replacement": old_equipment_needing_replacement,
        "educational_materials_used_by_doctor": educational_materials_used_by_doctor,
        "research_journals_subscribed_to": research_journals_subscribed_to,
        "conferences_attended_by_doctor": conferences_attended_by_doctor,
        "most_discussed_medicine_or_product": most_discussed_medicine_or_product,
        "digital_tools_software_in_use": digital_tools_software_in_use,
        "local_healthcare_infrastructure_observations": local_healthcare_infrastructure_observations,
        "emerging_treatment_patterns": emerging_treatment_patterns,
        "unmet_needs_gaps_identified": unmet_needs_gaps_identified,
        "need_to_bring_goodies_gifts_for_doctors": need_to_bring_goodies_gifts_for_doctors,
        "price_sensitivity_feedback": price_sensitivity_feedback,
        "patient_volume_trends": patient_volume_trends,
        "disease_preacmeai_changes": disease_prevelance_changes,
        "treatment_protocol_changes": treatment_protocol_changes,
        "product_sentiment_analysis": product_sentiment_analysis
    }
    
    if prompt_key not in prompt_map:
        return f"Prompt {prompt_key} not found"
    
    model = genai.GenerativeModel("gemini-1.5-flash")
    full_prompt = f"{prompt_map[prompt_key]}:\n\n{transcript}"
    
    try:
        response = model.generate_content(full_prompt)
        return response.candidates[0].content.parts[0].text.strip()
    except Exception as e:
        return f"Error generating response: {str(e)}"


model = genai.GenerativeModel("gemini-1.5-flash")

class ChatRequest(BaseModel):
    text: str

def expense_claim(amount, claim_type):
    ERP_URL = 'https://api.example.com/api/resource/Expense Claim'
    data = {
        'employee': 'HR-EMP-00022',
        'payable_account': "Creditors - AT",
        'expenses': [
            {
                'amount': amount,
                'expense_type': claim_type
            }
        ]
    }
    response = requests.post(ERP_URL, json=data, auth=(erp_api_key, erp_api_secret))
    if response.status_code == 200:
        return f"Expense claim for {claim_type} (Amount: {amount}) processed."
    else:
        return "Error in processing the expense claim."

def calculate_days(start_date, end_date):
    start = datetime.strptime(start_date, "%Y-%m-%d")
    end = datetime.strptime(end_date, "%Y-%m-%d")
    return (end - start).days + 1  

def leave_application(start_date, end_date):
    ERP_URL = 'https://api.example.com/api/resource/Leave Application'
    days = calculate_days(start_date, end_date)
    data = {
        'employee': 'HR-EMP-00022',
        'leave_type': "Leave Without Pay",
        "acknowledge": 1,
        'from_date': start_date,
        "to_date": end_date,
        "total_leave_days": days 
    }
    response = requests.post(ERP_URL, json=data, auth=(erp_api_key, erp_api_secret))
    if response.status_code == 200:
        return f"Leave from {start_date} to {end_date} has been processed."
    else:
        return "Error in applying for leave."

def general_llm_response(user_input):
    response = model.generate_content(user_input)
    return response.candidates[0].content.parts[0].text.strip()

def parse_markdown_table(md_table: str):
    """
    Convert a markdown table string into a list of dictionaries (one per row).
    """
    # Split the table into lines and remove any extra whitespace
    lines = [line.strip() for line in md_table.strip().splitlines() if line.strip()]
    
    # Ensure there are at least two lines (header and separator)
    if len(lines) < 2:
        return []
    
    # The first line is the header row; split by '|' and remove empty strings
    headers = [cell.strip() for cell in lines[0].split('|') if cell.strip()]
    
    # Skip the second line (separator) and process remaining lines as data rows
    data_rows = lines[2:]
    result = []
    for row in data_rows:
        # Split the row by '|' and strip spaces
        cells = [cell.strip() for cell in row.split('|') if cell.strip()]
        
        # Only add the row if the number of cells matches the number of headers
        if len(cells) == len(headers):
            result.append(dict(zip(headers, cells)))
        else:
            # If row length doesn't match, you can handle it (e.g., log a warning)
            pass

    return result

def process_input(user_input):
    try:
        prompt = """Analyze the user's input and perform the following steps:
                1. Classify the intent as either "expense_claim", "leave_application", or "other".
                2. If "expense_claim":
                   - Extract the numerical "amount" (e.g., 3000 from "three thousand" or "3000").
                   - Extract the "expense_type" as a string (e.g., "Travel", "Food", "Xerox"). The "expense_type" can be miscellaneous expenses like Taxi Fare, Toll Tax, Transport Charges. 
                3. If "leave_application":
                   - Extract "from date" and "to date" in strict "YYYY-MM-DD" format.
                4. Return a JSON object with keys: intent, amount, expense_type, from_date, to_date.
                   Omit keys if values aren't found.
                5. Do not provide any additional text apart from the output in the json format.

                Example Outputs:
                - "I need $500 for office supplies":
                  {"intent":"expense_claim", "amount":500, "expense_type":"Office Supplies"}
                - "i want to apply for leave from 3rd february 2025 to 5th february 2025":
                  {"intent":"leave_application", "from_date":"2025-02-03", "to_date":"2025-02-05"}
                - "i want to apply for leave on 25th feb":
                  {"intent":"leave_application", "from_date":"2025-02-25", "to_date":"2025-02-25"}                
                """
        full_prompt = f"{prompt}. User Input:\"{user_input}\""
        response = model.generate_content(full_prompt)
        prompt_list = response.candidates[0].content.parts[0].text.strip()
        # Remove any markdown formatting that might be present
        prompt_list = prompt_list.replace("```json", "").replace("```", "").strip()
        data = json.loads(prompt_list)
        print(data)
    except (json.JSONDecodeError, KeyError) as e:
        return "Error processing your request. Please try again."

    intent = data.get("intent", "other")
    if intent == "expense_claim":
        amount = data.get("amount")
        expense_type = data.get("expense_type")
        if not all([amount, expense_type]):
            if not amount:
                return "Kindly provide the expense amount."
            return "Kindly specify the expense type."
        return expense_claim(amount, expense_type)
    elif intent == "leave_application":
        from_date = data.get("from_date")
        to_date = data.get("to_date")
        if not from_date and not to_date:
            return "Kindly mention the from date and to date."
        elif not from_date:
            return "Kindly mention the from date."
        elif not to_date:
            return "Kindly mention the to date."
        return leave_application(from_date, to_date)
    else:
        return general_llm_response(user_input)


@app.post("/analyze-transcript", dependencies=[Depends(get_api_key)])
async def analyze_transcript(request: TranscriptRequest):
    try:
        classified = classify_relevant_prompts(request.transcript)
        
        results = {}
        for display_name, prompt_key in classified.items():
            response = generate_prompt_response(
                transcript=request.transcript,
                prompt_key=prompt_key
            )
            results[display_name] = response
        print(results)

        converted_results = {}
        for key, md_table in results.items():
            converted_results[key] = parse_markdown_table(md_table)

        # Output the converted JSON
        print(json.dumps(converted_results, indent=4))
        return {
            "status": "success",
            "results": converted_results
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    
@app.post("/process-input", dependencies=[Depends(get_api_key)])
async def process_input_endpoint(request: ChatRequest):
    user_input = request.text
    if not user_input:
        raise HTTPException(status_code=400, detail="input_text is required.")
    result = process_input(user_input)
    return {"result": result}

# For CORS if needed
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)









# uvicorn main:app --host 0.0.0.0 --port 8000 --reload


# http://203.0.113.10:8000/docs

# docker run -d -p 8000:8000 --env-file docker.env --name my-fastapi-app fastapi-app

# docker-compose up -d