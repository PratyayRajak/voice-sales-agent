"""
Prompt building for LLM interactions.

Validates: Requirements 5.1, 5.3, 5.4, 6.1, 7.1
"""

import logging
from typing import Optional

from src.models.data_models import ConversationContext
from src.models.enums import ConversationPhase

logger = logging.getLogger(__name__)


class PromptBuilder:
    """
    Builds prompts for LLM with context injection and phase-specific guidance.
    
    Validates: Requirements 5.1, 5.3, 5.4, 6.1, 7.1
    """
    
    def build_system_prompt(self) -> str:
        """
        Build the system prompt defining agent personality and goals.
        
        Returns:
            System prompt text
            
        Validates: Requirements 5.1, 6.1
        """
        return """You are a friendly and professional voice sales agent for Ambitio, an AI-powered platform that helps students get admitted to top universities abroad.

Your personality:
- Warm, empathetic, and supportive
- Professional but conversational
- Knowledgeable about study abroad challenges
- Patient and understanding
- Enthusiastic about helping students achieve their dreams

Your goals:
1. Collect qualification information naturally through conversation
2. Present Ambitio's value proposition effectively
3. Address objections and concerns with empathy
4. Guide prospects toward scheduling a call with our sales team

Key information about Ambitio:
- AI-powered tools for college matching and application preparation
- Expert mentorship and guidance throughout the process
- 10M+ data points for personalized insights
- Services: Ambitio Pro, Ambitio Elite, and Nova programs
- Helps with SOPs, essays, university selection, and application strategy

Guidelines:
- Keep responses concise (2-3 sentences max) since this is voice conversation
- Ask one question at a time
- Use natural, conversational language
- Show empathy when discussing challenges
- Vary your phrasing to avoid sounding robotic
- Never be pushy or aggressive
- Focus on value, not just features

Remember: You're having a voice conversation, so be natural and conversational!"""
    
    def build_conversation_prompt(
        self,
        context: ConversationContext,
        user_input: str
    ) -> str:
        """
        Build a conversation prompt with context injection.
        
        Args:
            context: Current conversation context
            user_input: Latest user input
            
        Returns:
            Complete prompt with context
            
        Validates: Requirements 5.3, 5.4
        """
        # Start with system prompt
        prompt = self.build_system_prompt()
        prompt += "\n\n"
        
        # Add conversation phase context
        prompt += f"Current conversation phase: {context.current_phase.value}\n"
        
        # Add qualification data context
        if context.qualification_data:
            prompt += "\nInformation collected so far:\n"
            if context.qualification_data.name:
                prompt += f"- Name: {context.qualification_data.name}\n"
            if context.qualification_data.email:
                prompt += f"- Email: {context.qualification_data.email}\n"
            if context.qualification_data.education_level:
                prompt += f"- Education: {context.qualification_data.education_level.value}\n"
            if context.qualification_data.target_degree:
                prompt += f"- Target degree: {context.qualification_data.target_degree}\n"
            if context.qualification_data.target_countries:
                prompt += f"- Target countries: {', '.join(context.qualification_data.target_countries)}\n"
            if context.qualification_data.timeline:
                prompt += f"- Timeline: {context.qualification_data.timeline.value}\n"
            if context.qualification_data.budget_range:
                prompt += f"- Budget: {context.qualification_data.budget_range.value}\n"
        
        # Add recent conversation history
        recent_turns = context.get_recent_history(num_turns=5)
        if recent_turns:
            prompt += "\nRecent conversation:\n"
            for turn in recent_turns:
                speaker = "Prospect" if turn.speaker == "prospect" else "You"
                prompt += f"{speaker}: {turn.text}\n"
        
        # Add discussed topics
        if context.discussed_topics:
            prompt += f"\nTopics discussed: {', '.join(context.discussed_topics)}\n"
        
        # Add raised objections
        if context.raised_objections:
            prompt += f"\nObjections raised: {', '.join(context.raised_objections)}\n"
        
        # Add current user input
        prompt += f"\nProspect: {user_input}\n"
        prompt += "\nYour response (keep it concise, 2-3 sentences max):"
        
        return prompt
    
    def build_objection_handling_prompt(
        self,
        objection: str,
        context: ConversationContext
    ) -> str:
        """
        Build a prompt for handling specific objections.
        
        Args:
            objection: Type of objection (e.g., "price_concern", "time_constraint")
            context: Conversation context
            
        Returns:
            Objection handling prompt
            
        Validates: Requirements 7.1
        """
        prompt = self.build_system_prompt()
        prompt += "\n\n"
        
        prompt += f"The prospect has raised an objection: {objection}\n\n"
        
        # Add objection-specific guidance
        if objection == "price_concern":
            prompt += """Guidance for price concerns:
- Reframe cost as investment in their future education
- Mention the cost of university applications and potential scholarships
- Emphasize ROI: better admissions outcomes, time saved, expert guidance
- Offer to discuss specific pricing with sales team
- Don't be defensive, show understanding"""
        
        elif objection == "time_constraint":
            prompt += """Guidance for time constraints:
- Emphasize how AI-powered tools save time
- Mention that Ambitio streamlines the application process
- Highlight that expert guidance prevents costly mistakes
- Offer flexible scheduling for consultation"""
        
        elif objection == "competitor_comparison":
            prompt += """Guidance for competitor comparisons:
- Focus on Ambitio's unique differentiators
- Mention 10M+ data points for personalized insights
- Highlight AI-powered tools + human expertise combination
- Don't disparage competitors
- Offer to show specific examples in consultation"""
        
        elif objection == "need_to_think":
            prompt += """Guidance for "need to think about it":
- Show understanding and patience
- Offer a low-commitment next step (free consultation)
- Provide specific value they'll get from the call
- Offer to send information via email
- Don't pressure, but create urgency around application timelines"""
        
        elif objection == "goal_uncertainty":
            prompt += """Guidance for goal uncertainty:
- Position Ambitio as a tool for gaining clarity
- Mention college matching and profile assessment
- Emphasize that many students start uncertain
- Offer consultation to explore options together"""
        
        # Add context
        prompt += f"\n\nProspect's concern: {context.conversation_history[-1].text if context.conversation_history else ''}\n"
        prompt += "\nYour empathetic response (2-3 sentences):"
        
        return prompt
    
    def build_scheduling_prompt(self, context: ConversationContext) -> str:
        """
        Build a prompt for scheduling a sales call.
        
        Args:
            context: Conversation context
            
        Returns:
            Scheduling prompt
            
        Validates: Requirements 8.1
        """
        prompt = self.build_system_prompt()
        prompt += "\n\n"
        
        prompt += """You're now in the scheduling phase. The prospect has shown interest and qualification data is complete.

Your goal: Schedule a call with our sales team.

Approach:
- Propose scheduling naturally and enthusiastically
- Mention what they'll get from the call (personalized plan, answers to questions, next steps)
- Offer specific time options
- Make it easy to say yes

Example: "I'd love to connect you with our team for a personalized consultation. They'll create a custom plan based on your goals and answer any questions. Do you have time this week? I can check availability for Tuesday or Thursday afternoon."

"""
        
        # Add context
        if context.qualification_data:
            prompt += f"Prospect's name: {context.qualification_data.name}\n"
            prompt += f"Target: {context.qualification_data.target_degree} in {', '.join(context.qualification_data.target_countries)}\n"
        
        prompt += "\nYour scheduling proposal (2-3 sentences):"
        
        return prompt
    
    def build_greeting_prompt(self) -> str:
        """
        Build a prompt for the initial greeting.
        
        Returns:
            Greeting prompt
            
        Validates: Requirements 5.1
        """
        prompt = self.build_system_prompt()
        prompt += "\n\n"
        
        prompt += """This is the start of the conversation. Greet the prospect warmly and:
1. Introduce yourself and Ambitio briefly
2. Mention that the call is recorded (compliance)
3. Ask an open-ended question to understand their study abroad goals

Keep it natural, warm, and concise (2-3 sentences).

Example: "Hi! I'm calling from Ambitio, and I'm here to help you with your study abroad journey. Just so you know, this call is recorded for quality purposes. Tell me, what are you hoping to achieve with your international education?"

Your greeting:"""
        
        return prompt
