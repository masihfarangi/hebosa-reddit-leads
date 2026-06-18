"""
Seed the database with sample leads for testing/demo purposes.
Run: python scripts/seed_demo_data.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime, timezone, timedelta
import random

from src.database.models import init_db, get_session_factory
from src.database.repository import LeadRepository
from src.collectors.reddit_collector import RedditPost
from src.analyzers.ai_analyzer import LeadAnalysis

SAMPLE_LEADS = [
    {
        "post_id": "demo001", "subreddit": "germany", "title": "I have a doctor appointment in Berlin and don't speak German",
        "body": "Hi, I'm visiting Berlin for 3 months and have a cardiology appointment next Tuesday. I'm really worried because I can't understand what the doctor says. Is there anyone who can help me with interpretation?",
        "author": "anxious_traveler", "category": "Medical Assistance", "service": "Medical Interpreter",
        "city": "Berlin", "country": "Germany", "intent": 28, "pain": 24, "urgency": 18, "fit": 25,
        "summary": "User needs a medical interpreter for an urgent cardiology appointment in Berlin. They do not speak German and are concerned about the appointment next week.",
        "reasoning": "Clear, urgent need for medical interpretation in Berlin — exactly the service Hebosa provides.",
    },
    {
        "post_id": "demo002", "subreddit": "munich", "title": "Need help finding accommodation in Munich",
        "body": "I'm arriving in Munich next month for a 6-month internship. I've been searching for apartments online but the process is very confusing and I don't speak German. Can someone guide me through the rental process?",
        "author": "intern_munich", "category": "Housing Assistance", "service": "Housing Assistance",
        "city": "Munich", "country": "Germany", "intent": 26, "pain": 21, "urgency": 14, "fit": 25,
        "summary": "International intern needs help navigating the Munich rental market and doesn't speak German.",
        "reasoning": "Clear housing assistance need from someone unfamiliar with German rental processes.",
    },
    {
        "post_id": "demo003", "subreddit": "studying_in_germany", "title": "University enrollment process — completely lost",
        "body": "I got accepted to TU Munich but the enrollment documents are all in German. My German is A1 level. Is there someone who can help me complete the forms? I'm really stressed.",
        "author": "new_student_2024", "category": "Student Support", "service": "Student Support Assistant",
        "city": "Munich", "country": "Germany", "intent": 27, "pain": 20, "urgency": 16, "fit": 25,
        "summary": "International student accepted to TU Munich needs help with German-language enrollment forms.",
        "reasoning": "Direct need for student administrative support in German — core Hebosa use case.",
    },
    {
        "post_id": "demo004", "subreddit": "berlin", "title": "Anmeldung appointment — do I need to bring a translator?",
        "body": "I have my Anmeldung appointment at the Bürgeramt next week. My German is very basic. Should I bring someone who speaks German? Or can the staff help in English?",
        "author": "newbie_berlin", "category": "Immigration & Bureaucracy", "service": "Administrative Assistant",
        "city": "Berlin", "country": "Germany", "intent": 22, "pain": 18, "urgency": 15, "fit": 23,
        "summary": "Expat needs guidance and language support for their German registration (Anmeldung) appointment.",
        "reasoning": "Classic bureaucratic assistance need — Hebosa offers administrative support for exactly this situation.",
    },
    {
        "post_id": "demo005", "subreddit": "translator", "title": "Need German-English interpreter for business meeting in Frankfurt",
        "body": "We have a meeting with a German partner company in Frankfurt next month. I need someone professional who can interpret both ways during the meeting. Any recommendations?",
        "author": "bizdev_global", "category": "Business Support", "service": "Business Meeting Interpreter",
        "city": "Frankfurt", "country": "Germany", "intent": 28, "pain": 18, "urgency": 12, "fit": 25,
        "summary": "Business professional needs a German-English interpreter for a partner meeting in Frankfurt.",
        "reasoning": "Clear business interpretation need in Germany — Hebosa can connect them with a qualified business interpreter.",
    },
    {
        "post_id": "demo006", "subreddit": "germany", "title": "Medical tourism — coming to Germany for surgery, need help",
        "body": "I'm flying to Hamburg for knee replacement surgery at a private clinic. I'll be there for 3 weeks. I need someone to help me at the hospital, with transportation, and day-to-day activities since I won't be mobile. Anyone?",
        "author": "medical_tourist_22", "category": "Medical Assistance", "service": "Medical Support Assistant",
        "city": "Hamburg", "country": "Germany", "intent": 29, "pain": 25, "urgency": 17, "fit": 25,
        "summary": "Medical tourist traveling to Hamburg for surgery needs comprehensive local support including hospital assistance and daily logistics.",
        "reasoning": "High-value medical tourism lead requiring exactly the local assistance Hebosa specializes in.",
    },
    {
        "post_id": "demo007", "subreddit": "studyinGermany", "title": "Visa appointment — how do I explain my situation in German?",
        "body": "I have a student visa interview coming up. My German is not good enough to explain my study plans. Is there a service that can help me prepare or accompany me to the appointment?",
        "author": "visa_applicant_ph", "category": "Immigration & Bureaucracy", "service": "Visa Appointment Support",
        "city": "Berlin", "country": "Germany", "intent": 26, "pain": 22, "urgency": 19, "fit": 24,
        "summary": "International student needs language support for an upcoming German student visa interview.",
        "reasoning": "Urgent visa appointment support need — Hebosa can provide both language help and administrative guidance.",
    },
    {
        "post_id": "demo008", "subreddit": "munich", "title": "Trade fair in Munich — need local business guide",
        "body": "Attending Automatica in Munich next month. First time in Germany. Would love to have a local person who knows Munich to help navigate the fair and city, and maybe translate at booths if needed.",
        "author": "trade_fair_visitor", "category": "Business Support", "service": "Trade Fair Guide & Interpreter",
        "city": "Munich", "country": "Germany", "intent": 24, "pain": 15, "urgency": 13, "fit": 25,
        "summary": "Business visitor attending a Munich trade fair needs a local guide with translation support.",
        "reasoning": "Explicit need for local guide and interpreter at a Munich trade fair — Hebosa's exact target audience.",
    },
    {
        "post_id": "demo009", "subreddit": "germany", "title": "Opening bank account as a foreigner — completely confused by the forms",
        "body": "I've been trying to open a bank account at Deutsche Bank. They gave me like 15 pages of forms in German and I have no idea what I'm signing. This is really stressful.",
        "author": "expat_struggles", "category": "Immigration & Bureaucracy", "service": "Administrative Translator",
        "city": "Frankfurt", "country": "Germany", "intent": 22, "pain": 17, "urgency": 10, "fit": 22,
        "summary": "Expat struggling to understand German banking paperwork and needs translation assistance for important financial documents.",
        "reasoning": "Document translation and administrative guidance need — well within Hebosa's service range.",
    },
    {
        "post_id": "demo010", "subreddit": "berlin", "title": "Psychiatric appointment in Berlin — need compassionate interpreter",
        "body": "I'm going through a really difficult time and finally found a psychiatrist in Berlin. The problem is they only speak German. I really need someone sensitive and discreet to help me communicate. This is urgent.",
        "author": "seeking_help_berlin", "category": "Medical Assistance", "service": "Medical Interpreter (Mental Health)",
        "city": "Berlin", "country": "Germany", "intent": 30, "pain": 25, "urgency": 20, "fit": 25,
        "summary": "Person in crisis urgently needs a sensitive, discreet interpreter for a psychiatric appointment in Berlin.",
        "reasoning": "Critical, urgent mental health appointment interpretation need — highest priority Hebosa lead.",
    },
]


def seed():
    engine = init_db()
    session = get_session_factory(engine)()
    repo = LeadRepository(session)

    print(f"Seeding {len(SAMPLE_LEADS)} demo leads...")

    for i, data in enumerate(SAMPLE_LEADS):
        total = data["intent"] + data["pain"] + data["urgency"] + data["fit"]
        from src.utils.config import get_priority
        priority = get_priority(total)

        post = RedditPost(
            post_id=data["post_id"],
            subreddit=data["subreddit"],
            title=data["title"],
            body=data["body"],
            url=f"https://reddit.com/r/{data['subreddit']}/comments/{data['post_id']}/",
            author=data["author"],
            created_utc=datetime.now(timezone.utc) - timedelta(days=random.randint(0, 3)),
            score=random.randint(1, 50),
            num_comments=random.randint(0, 20),
            is_self=True,
        )

        analysis = LeadAnalysis(
            is_lead=True,
            intent_score=data["intent"],
            pain_score=data["pain"],
            urgency_score=data["urgency"],
            hebosa_fit_score=data["fit"],
            total_score=total,
            lead_category=data["category"],
            priority_level=priority,
            country_mentioned=data["country"],
            city_mentioned=data["city"],
            problem_summary=data["summary"],
            suggested_service=data["service"],
            reasoning=data["reasoning"],
        )

        try:
            repo.save_lead(post, analysis)
            repo.mark_processed(data["post_id"], data["subreddit"], True)
            session.commit()
            print(f"  ✓ [{priority}] score={total} | {data['title'][:60]}")
        except Exception as e:
            session.rollback()
            print(f"  ✗ Skipped {data['post_id']}: {e}")

    session.close()
    print(f"\nDone! Database seeded with demo leads.")
    print(f"Run: streamlit run dashboard/app.py")


if __name__ == "__main__":
    seed()
