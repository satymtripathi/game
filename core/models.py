from django.db import models
import uuid
import random
import string

def generate_key():
    """Generate a random 2-character alphanumeric key."""
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=2))

class GameResponse(models.Model):
    session_uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    slot_id = models.CharField(max_length=1, blank=True, null=True)
    is_completed = models.BooleanField(default=False)
    unlock_key = models.CharField(max_length=2, blank=True, default='')
    
    q1_vote = models.TextField(blank=True)
    q2_vote = models.TextField(blank=True)
    q3_vote = models.TextField(blank=True)
    q4_vote = models.TextField(blank=True)
    q5_vote = models.TextField(blank=True)
    
    target_person = models.CharField(max_length=100, blank=True)
    good_msg = models.TextField(blank=True)
    roast_msg = models.TextField(blank=True)
    
    wildcard_target = models.CharField(max_length=100, blank=True)
    wildcard_msg = models.TextField(blank=True)
    
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Seat {self.slot_id} - Key: {self.unlock_key}"
