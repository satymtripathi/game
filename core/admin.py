from django.contrib import admin
from .models import GameResponse

@admin.register(GameResponse)
class GameResponseAdmin(admin.ModelAdmin):
    list_display = ('q1_vote', 'q2_vote', 'q3_vote', 'target_person', 'timestamp')
    list_filter = ('timestamp',)
    search_fields = ('q1_vote', 'q2_vote', 'q3_vote', 'target_person', 'roast_msg')
