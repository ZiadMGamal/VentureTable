"""Mock LLM Client - Deterministic offline responses for demo/testing."""
import asyncio
from typing import AsyncGenerator, Optional


class MockLLMClient:
    """Mock LLM that returns deterministic responses based on prompt content."""

    def __init__(self):
        pass

    async def stream_chat(
        self, messages: list[dict], language: str = "en"
    ) -> AsyncGenerator[dict, None]:
        """Stream a mock response."""
        # Extract key info from messages
        user_msg = ""
        facts_text = ""
        for msg in messages:
            if msg["role"] == "user":
                user_msg = msg["content"]
            if msg["role"] == "system":
                pass

        # Check for facts in user message
        has_competitors = "COMPETITORS" in user_msg
        has_demographics = "DEMOGRAPHICS" in user_msg or "Median Household Income" in user_msg
        has_costs = "COST ESTIMATES" in user_msg
        no_data = "NO DATA AVAILABLE" in user_msg or "NO SPECIFIC DATA" in user_msg

        # Determine response based on content
        if language == 'ar':
            response = self._arabic_response(has_competitors, has_demographics, has_costs, no_data, user_msg)
        else:
            response = self._english_response(has_competitors, has_demographics, has_costs, no_data, user_msg)

        # Stream word by word with small delay
        words = response.split()
        for i, word in enumerate(words):
            await asyncio.sleep(0.01)  # Simulate streaming
            is_last = (i == len(words) - 1)
            yield {
                "content": word + (" " if not is_last else ""),
                "done": is_last
            }

    def _english_response(
        self, has_competitors: bool, has_demographics: bool,
        has_costs: bool, no_data: bool, user_msg: str
    ) -> str:
        """Generate English response."""
        if no_data:
            return "I don't have enough data to answer that question. Our dataset doesn't contain information for that specific area or query."

        if has_costs:
            return ("Based on the cost assumptions for this borough, here are the estimated startup and monthly costs. "
                   "Remember these are rough assumptions — you can edit cost_bands.csv to adjust them for your specific situation. "
                   "The one-time costs include equipment, rent deposit, licenses, initial inventory, and marketing launch. "
                   "Monthly costs cover rent, staff, utilities, insurance, and ongoing marketing.")

        if has_competitors and has_demographics:
            return ("Based on the latest NYC inspection data and Census demographics for this area, "
                   "I can see the competitive landscape and local income levels. "
                   "The data shows specific competitors with their inspection grades and the area's median household income. "
                   "All figures are sourced from NYC DOHMH inspections and US Census ACS 5-year estimates.")

        if has_competitors:
            return ("According to the NYC restaurant inspection data, I found competitors matching your cuisine in this area. "
                   "Each has their latest inspection grade and score. "
                   "Data source: NYC DOHMH Restaurant Inspections.")

        if has_demographics:
            return ("The area demographics from US Census ACS 5-year data show the median household income and population. "
                   "This helps assess the customer base for your restaurant concept. "
                   "Source: US Census ACS 5-year.")

        # General/opinion response
        return ("That's a great question. Based on general restaurant industry knowledge, "
               "I can offer some perspective, but please note this is not backed by specific local data from our sources. "
               "For data-backed answers, try asking about competitor counts, inspection grades, or local income levels.")

    def _arabic_response(
        self, has_competitors: bool, has_demographics: bool,
        has_costs: bool, no_data: bool, user_msg: str
    ) -> str:
        """Generate Arabic response (Egyptian dialect style)."""
        if no_data:
            return "مفيش بيانات كافية للإجابة على السؤال ده. قاعدة البيانات مش فيها معلومات للمنطقة أو الاستعلام ده."

        if has_costs:
            return ("بناءً على افتراضات التكاليف لل borough ده، هنا تقدير للتكاليف الأولية والشهرية. "
                   "تذكر إن دي افتراضات تقريبية — ممكن تعدل cost_bands.csv عشان تناسب وضعك. "
                   "التكاليف الأولية بتشمل معدات، عربون إيجار، تراخيص، مخزون أولي، وتسويق الافتتاح. "
                   "التكاليف الشهرية بتغطي الإيجار، المرتبات، المرافق، التأمين، والتسويق المستمر.")

        if has_competitors and has_demographics:
            return ("بناءً على أحدث بيانات تفتيش المطاعم في NYC وبيانات التعداد للمنطقة دي، "
                   "أقدر أشوف المنافسة المحلية ومستويات الدخل. البيانات بتظهر المنافسين مع درجات التفتيش "
                   "و median household income للمنطقة. كل الأرقام من NYC DOHMH و US Census ACS 5-year.")

        if has_competitors:
            return ("حسب بيانات تفتيش مطاعم NYC، لقيت منافسين لنفس المطبخ في المنطقة دي. "
                   "كل واحد عنده آخر درجة تفتيش وسكور. المصدر: NYC DOHMH Restaurant Inspections.")

        if has_demographics:
            return ("بيانات الديموغرافيات من US Census ACS 5-year بتظهر median household income والسكان. "
                   "دي بتساعد تقيم قاعدة العملاء لمطعمك. المصدر: US Census ACS 5-year.")

        # General/opinion response
        return ("سؤال ممتاز. بناءً على المعرفة العامة بصناعة المطاعم، أقدر أقدم وجهة نظر، "
               "لكن رجاء لاحظ إن ده مش مدعوم ببيانات محلية محددة من مصادرنا. "
               "للإجابات المبنية على بيانات، اسأل عن عدد المنافسين، درجات التفتيش، أو مستويات الدخل المحلية.")

