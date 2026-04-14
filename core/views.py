import json
import random
from django.shortcuts import render
from django.http import JsonResponse
from .models import GameResponse, generate_key

DEFAULT_PLAYERS = ["Farhan", "Shivam", "Tanay", "Priya", "Sahithya", "Sanjana", "Harshitha", "Sindhu", "Satyam T", "Satyam Jha"]

def index(request):
    return render(request, 'core/index.html')

def get_players(request):
    return JsonResponse(DEFAULT_PLAYERS, safe=False)

def get_slot_status(request):
    total = len(DEFAULT_PLAYERS)
    slots = [chr(65 + i) for i in range(total)]
    completed = list(GameResponse.objects.filter(is_completed=True).values_list('slot_id', flat=True))
    occupied = list(GameResponse.objects.filter(is_completed=False).exclude(slot_id__in=completed).values_list('slot_id', flat=True))
    return JsonResponse({
        "locked": completed,
        "occupied": occupied,
        "all": slots,
        "total": total,
        "completed_count": len(completed)
    })

def save_partial_response(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            uid = data.get('session_uuid')
            slot = data.get('slot_id')
            if not uid or not slot:
                return JsonResponse({"error": "Missing session or slot"}, status=400)
            
            if GameResponse.objects.filter(slot_id=slot, is_completed=True).exclude(session_uuid=uid).exists():
                return JsonResponse({"status": "error", "reason": "Seat already finalized."}, status=403)

            obj, created = GameResponse.objects.update_or_create(
                session_uuid=uid,
                defaults={'slot_id': slot}
            )
            
            for key in ['q1_vote','q2_vote','q3_vote','q4_vote','q5_vote',
                        'target_person','good_msg','roast_msg',
                        'wildcard_target','wildcard_msg']:
                if key in data:
                    setattr(obj, key, data[key])
            
            if data.get('is_completed') and not obj.is_completed:
                obj.is_completed = True
                obj.unlock_key = generate_key()
            
            obj.save()
            
            response_data = {"status": "saved"}
            if obj.is_completed and obj.unlock_key:
                response_data["unlock_key"] = obj.unlock_key
            
            return JsonResponse(response_data)
        except Exception as e:
            return JsonResponse({"status": "error", "reason": str(e)}, status=500)
    return JsonResponse({"status": "error"}, status=405)

def validate_keys(request):
    """
    Validates Collective Keys. 
    Keys are sorted Alphabetically then Numerically for comparison.
    """
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            submitted_keys_str = data.get('keys', '')
            
            # Get all real keys from completed sessions
            real_keys = list(GameResponse.objects.filter(is_completed=True).values_list('unlock_key', flat=True))
            total = len(DEFAULT_PLAYERS)
            
            if len(real_keys) < total:
                return JsonResponse({"status": "LOCKED", "current": len(real_keys), "target": total})
            
            # Parsing logic: can be spaces, commas, or just a long string of 2-char blocks
            # If user enters ABC1D2, we split into ['AB', 'C1', 'D2']
            raw_input = submitted_keys_str.replace(',', ' ').upper()
            parts = raw_input.split()
            
            # If they entered a single long string, split it into 2-char chunks
            if len(parts) == 1 and len(parts[0]) > 2:
                s = parts[0]
                submitted = [s[i:i+2] for i in range(0, len(s), 2)]
            else:
                submitted = [p.strip() for p in parts if p.strip()]

            # Custom sorting rule: Alphabet first, then numbers
            def key_sort_score(k):
                # Letters A-Z (ASCII 65-90) ranked before 0-9 (ASCII 48-57)
                # We can just check if char is alpha or digit
                # To make letters first, we map alpha to 0 and digit to 1
                c1 = k[0]
                priority = 0 if c1.isalpha() else 1
                return (priority, k)

            sorted_real = sorted(real_keys, key=key_sort_score)
            sorted_submitted = sorted(submitted, key=key_sort_score)
            
            if sorted_submitted == sorted_real:
                return JsonResponse({"status": "UNLOCKED"})
            else:
                # Find mismatch
                real_set = set(real_keys)
                sub_set = set(submitted)
                missing = len(real_set - sub_set)
                return JsonResponse({
                    "status": "INVALID", 
                    "message": f"Lock mismatch. {missing} key(s) missing or incorrect."
                })
        except Exception as e:
            return JsonResponse({"status": "error", "reason": str(e)}, status=500)
    return JsonResponse({"status": "error"}, status=405)

def get_results(request):
    completed = list(GameResponse.objects.filter(is_completed=True))
    count = len(completed)
    total = len(DEFAULT_PLAYERS)
    
    if count < total:
        return JsonResponse({"status": "LOCKED", "current": count, "target": total})

    random.shuffle(completed)
    questions = {
        "q1_vote": "Who you like least in the office? 🌶️",
        "q2_vote": "Whom you trust most in the office? 🤝",
        "q3_vote": "Who does most dramatic behavior? 🎭",
        "q4_vote": "Who is most mysterious? 🕵️",
        "q5_vote": "Who has big heart in the office? ❤️"
    }

    raw_data = []
    for resp in completed:
        raw_data.append({
            "votes": {"q1": resp.q1_vote, "q2": resp.q2_vote, "q3": resp.q3_vote, "q4": resp.q4_vote, "q5": resp.q5_vote},
            "roast": {"target": resp.target_person, "good": resp.good_msg, "bad": resp.roast_msg},
            "wildcard": {"target": resp.wildcard_target, "msg": resp.wildcard_msg}
        })

    awards = []
    qs = GameResponse.objects.filter(is_completed=True)
    for field, label in questions.items():
        all_res = qs.values_list(field, flat=True)
        scores = {}
        for res in all_res:
            names = [n.strip() for n in res.split(',') if n.strip()]
            for i, name in enumerate(names):
                weight = 1.0 if i == 0 else 0.5
                scores[name] = scores.get(name, 0) + weight
        if scores:
            winner = max(scores, key=scores.get)
            awards.append({"label": label, "name": winner, "count": round(scores[winner], 1)})

    return JsonResponse({"status": "OPEN", "raw_responses": raw_data, "awards": awards, "questions": questions})

def reset_game(request):
    if request.method == 'POST':
        GameResponse.objects.all().delete()
        return JsonResponse({"status": "reset"})
    return JsonResponse({"status": "error"}, status=405)

def get_live_stats(request):
    total = len(DEFAULT_PLAYERS)
    count = GameResponse.objects.filter(is_completed=True).count()
    return JsonResponse({"status": "LOCKED", "current": count, "target": total})
