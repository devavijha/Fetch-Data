import json
import logging
from typing import List, Optional, Dict, Any
import openai
from openai import OpenAI

from app.models.schemas import FAQSchema, BrandContextSchema
from app.utils.config import get_settings

logger = logging.getLogger(__name__)


class LLMService:
    """Service for using LLM to structure unorganized data"""
    
    def __init__(self):
        self.settings = get_settings()
        self.client = None
        if self.settings.OPENAI_API_KEY:
            self.client = OpenAI(api_key=self.settings.OPENAI_API_KEY)
    
    async def extract_faqs(self, text_content: str) -> List[FAQSchema]:
        """Extract and structure FAQs from unorganized text"""
        if not self.client:
            logger.warning("OpenAI API key not configured, using basic FAQ extraction")
            return self._extract_faqs_basic(text_content)
        
        try:
            prompt = f"""
            Extract FAQ (Frequently Asked Questions) from the following text content.
            Return the result as a JSON array with objects containing 'question' and 'answer' fields.
            Focus on customer service related questions about payments, shipping, returns, etc.
            
            Text content:
            {text_content[:3000]}  # Limit text to avoid token limits
            
            Expected JSON format:
            [
                {{"question": "Do you have COD as a payment option?", "answer": "Yes, we do have"}},
                {{"question": "What is your return policy?", "answer": "..."}}
            ]
            """
            
            response = self.client.chat.completions.create(
                model=self.settings.OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": "You are an expert at extracting structured FAQ data from website content."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=2000
            )
            
            content = response.choices[0].message.content.strip()
            
            # Try to extract JSON from the response
            try:
                # Remove potential markdown formatting
                if content.startswith('```json'):
                    content = content[7:]
                if content.endswith('```'):
                    content = content[:-3]
                
                faqs_data = json.loads(content)
                
                faqs = []
                for faq_data in faqs_data:
                    if isinstance(faq_data, dict) and 'question' in faq_data and 'answer' in faq_data:
                        faqs.append(FAQSchema(
                            question=faq_data['question'],
                            answer=faq_data['answer'],
                            category=faq_data.get('category')
                        ))
                
                return faqs[:20]  # Limit to 20 FAQs
                
            except json.JSONDecodeError:
                logger.error("Failed to parse LLM response as JSON")
                return self._extract_faqs_basic(text_content)
                
        except Exception as e:
            logger.error(f"Error using LLM for FAQ extraction: {e}")
            return self._extract_faqs_basic(text_content)
    
    def _extract_faqs_basic(self, text_content: str) -> List[FAQSchema]:
        """Basic FAQ extraction without LLM"""
        faqs = []
        
        # Look for common Q&A patterns
        import re
        
        # Pattern 1: Q: ... A: ...
        qa_pattern = r'Q[:\.]?\s*([^?]+\?)\s*A[:\.]?\s*([^Q]+?)(?=Q[:\.]|$)'
        matches = re.findall(qa_pattern, text_content, re.IGNORECASE | re.DOTALL)
        
        for question, answer in matches:
            faqs.append(FAQSchema(
                question=question.strip(),
                answer=answer.strip()
            ))
        
        # Pattern 2: Questions ending with ? followed by answers
        question_pattern = r'([^.!?]*\?)\s*([^?]{50,200})'
        matches = re.findall(question_pattern, text_content)
        
        for question, answer in matches:
            if any(keyword in question.lower() for keyword in ['payment', 'shipping', 'return', 'cod', 'delivery']):
                faqs.append(FAQSchema(
                    question=question.strip(),
                    answer=answer.strip()
                ))
        
        return faqs[:10]  # Limit to 10 FAQs
    
    async def extract_brand_context(self, store_name: str, homepage_content: str, about_content: str) -> Optional[BrandContextSchema]:
        """Extract and structure brand context information"""
        if not self.client:
            return self._extract_brand_context_basic(store_name, homepage_content, about_content)
        
        try:
            content_to_analyze = f"""
            Store Name: {store_name}
            
            Homepage Content:
            {homepage_content[:2000]}
            
            About Us Content:
            {about_content[:2000]}
            """
            
            prompt = f"""
            Extract brand context information from the following e-commerce store content.
            Return the result as a JSON object with the following structure:
            
            {{
                "name": "Brand Name",
                "description": "Brief brand description",
                "about_us": "About us content",
                "mission": "Brand mission statement",
                "story": "Brand story",
                "values": ["value1", "value2", "value3"]
            }}
            
            Store Content:
            {content_to_analyze}
            """
            
            response = self.client.chat.completions.create(
                model=self.settings.OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": "You are an expert at extracting structured brand information from website content."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=1000
            )
            
            content = response.choices[0].message.content.strip()
            
            # Try to extract JSON from the response
            try:
                if content.startswith('```json'):
                    content = content[7:]
                if content.endswith('```'):
                    content = content[:-3]
                
                brand_data = json.loads(content)
                
                return BrandContextSchema(
                    name=brand_data.get('name', store_name),
                    description=brand_data.get('description'),
                    about_us=brand_data.get('about_us'),
                    mission=brand_data.get('mission'),
                    story=brand_data.get('story'),
                    values=brand_data.get('values', [])
                )
                
            except json.JSONDecodeError:
                logger.error("Failed to parse LLM response as JSON for brand context")
                return self._extract_brand_context_basic(store_name, homepage_content, about_content)
                
        except Exception as e:
            logger.error(f"Error using LLM for brand context extraction: {e}")
            return self._extract_brand_context_basic(store_name, homepage_content, about_content)
    
    def _extract_brand_context_basic(self, store_name: str, homepage_content: str, about_content: str) -> BrandContextSchema:
        """Basic brand context extraction without LLM"""
        # Extract brand name from store name
        name = store_name.split(' - ')[0].split(' | ')[0].strip()
        
        # Use about content as description if available
        description = None
        if about_content:
            # Take first 500 characters as description
            description = about_content[:500].strip()
        
        return BrandContextSchema(
            name=name,
            description=description,
            about_us=about_content if about_content else None
        )
    
    async def analyze_competitors(self, original_brand: str, competitor_data: List[Dict]) -> str:
        """Analyze competitors and provide insights"""
        if not self.client or not competitor_data:
            return "Competitor analysis requires OpenAI API configuration."
        
        try:
            competitors_summary = []
            for comp in competitor_data[:3]:  # Analyze top 3 competitors
                competitors_summary.append({
                    "name": comp.get('store_name', 'Unknown'),
                    "products": comp.get('total_products', 0),
                    "social_presence": len(comp.get('social_handles', [])),
                    "has_policies": bool(comp.get('policies'))
                })
            
            prompt = f"""
            Analyze the competitive landscape for the brand "{original_brand}" based on the following competitor data:
            
            {json.dumps(competitors_summary, indent=2)}
            
            Provide insights about:
            1. Market positioning
            2. Product range comparison
            3. Social media presence
            4. Policy completeness
            5. Recommendations for improvement
            
            Keep the analysis concise and actionable (max 500 words).
            """
            
            response = self.client.chat.completions.create(
                model=self.settings.OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": "You are a business analyst specializing in e-commerce competitive analysis."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=1000
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"Error in competitor analysis: {e}")
            return "Failed to generate competitor analysis."
