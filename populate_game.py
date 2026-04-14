import os
import django
import uuid
import random
import string

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'office_game.settings')
django.setup()

from core.models import GameResponse, generate_key

PLAYERS = ["Farhan", "Shivam", "Tanay", "Priya", "Sahithya", "Sanjana", "Harshitha", "Sindhu", "Satyam T", "Satyam Jha"]
SLOTS = [chr(65+i) for i in range(len(PLAYERS))]

GOOD_MSGS = [
    "Always brings positive energy to the team.",
    "Incredibly reliable and great at follow-through.",
    "Has amazing problem-solving skills.",
    "Excellent communicator and leader.",
    "They make the office environment better just by being there.",
    "Truly a team player who lifts everyone up.",
    "Always willing to help others without hesitation.",
    "Their dedication and hard work is inspiring.",
    "Creative thinker who brings fresh perspectives.",
    "Rock solid under pressure and inspires confidence."
]

ROAST_MSGS = [
    "Needs to work on time management big time.",
    "Should speak up more in meetings instead of staying silent.",
    "Has a habit of overcomplicating simple tasks.",
    "Takes too long to respond to messages.",
    "Sometimes too focused on their own work and misses the big picture.",
    "Could benefit from being more direct with feedback.",
    "Tends to overthink decisions instead of just executing.",
    "Should learn to delegate more instead of doing everything alone.",
    "Needs to stop multitasking and focus on one thing at a time.",
    "Could work on being more approachable when stressed."
]

WILDCARD_MSGS = [
    "You're secretly the funniest person in this office.",
    "I wish we worked together more on projects.",
    "You deserve way more recognition than you get.",
    "Your vibe keeps this office from falling apart.",
    "I've always respected how calmly you handle chaos.",
    "You are the real backbone of this team, don't ever doubt it.",
    "I think you're going to go far — don't settle here too long.",
    "Never change who you are — this office needs you.",
    "You have the best energy in the room, always.",
    "I low-key look up to you more than you know."
]

def populate():
    GameResponse.objects.all().delete()
    print("Database cleared.")

    random.shuffle(GOOD_MSGS)
    random.shuffle(ROAST_MSGS)
    random.shuffle(WILDCARD_MSGS)

    all_keys = []
    for i, slot in enumerate(SLOTS):
        def pick(n=2):
            return ",".join(random.sample(PLAYERS, n))

        key = generate_key()
        all_keys.append(key)

        GameResponse.objects.create(
            session_uuid=uuid.uuid4(),
            slot_id=slot,
            is_completed=True,
            unlock_key=key,
            q1_vote=pick(), q2_vote=pick(), q3_vote=pick(),
            q4_vote=pick(), q5_vote=pick(),
            target_person=random.choice(PLAYERS),
            good_msg=GOOD_MSGS[i],
            roast_msg=ROAST_MSGS[i],
            wildcard_target=random.choice(PLAYERS),
            wildcard_msg=WILDCARD_MSGS[i]
        )
        print(f"Populated Seat {slot}... Key: {key}")

    # Custom sorting rule: Alphabet first, then numbers
    def key_sort_score(k):
        c1 = k[0]
        priority = 0 if c1.isalpha() else 1
        return (priority, k)

    sorted_keys = sorted(all_keys, key=key_sort_score)
    combined = "".join(sorted_keys)

    print(f"\nSUCCESS: {len(SLOTS)}/{len(SLOTS)} Seats finalized.")
    print(f"SORTED COLLECTIVE KEY: {' '.join(sorted_keys)}")
    print(f"MASTER PASSWORD STRING: {combined}")

if __name__ == '__main__':
    populate()
