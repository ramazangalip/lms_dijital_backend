import time
from django.core.management.base import BaseCommand
from contents.models import QuizQuestion
from contents.views import call_openrouter_ai


class Command(BaseCommand):
    help = 'Boş olan tüm soru analizlerini (explanation) AI ile doldurur.'

    def handle(self, *args, **options):
        # Sadece açıklaması boş olan soruları getir
        questions = QuizQuestion.objects.filter(explanation__isnull=True) | QuizQuestion.objects.filter(explanation="")
        
        count = questions.count()
        if count == 0:
            self.stdout.write(self.style.SUCCESS("Tüm soruların açıklaması zaten dolu!"))
            return

        self.stdout.write(self.style.NOTICE(f"{count} soru için analiz üretiliyor..."))

        for idx, question in enumerate(questions):
            # Şıkları metin haline getir (AI'nın doğru şıkkı bilmesi için)
            options_text = "\n".join([f"- {opt.option_text} ({'DOĞRU' if opt.is_correct else 'YANLIŞ'})" for opt in question.options.all()])
            
            prompt = (
    f"Soru: {question.question_text}\n"
    f"Şıklar:\n{options_text}\n\n"
    "GÖREV: Sen bir Excel uzmanı ve samimi bir öğretmensin. "
    "Öğrenci bu soruyu yanlış yaptı. Ona 'ders notuna bak' gibi geçiştirici cümleler kurma! "
    "Bunun yerine; doğru şıkkın neden doğru olduğunu ve yanlış şıklardaki mantık hatasını "
    "maksimum 3 cümlede, 'Hadi gel bakalım,' veya 'Aslında buradaki püf noktası şu:' gibi "
    "öğrenciyi motive eden bir dille açıkla."
)

            try:
                analysis_text = call_openrouter_ai(prompt, temperature=0.7, timeout=30).strip()
                
                # Veritabanına kaydet
                question.explanation = analysis_text
                question.save()

                self.stdout.write(self.style.SUCCESS(f"[{idx+1}/{count}] Tamamlandı: {question.question_text[:30]}..."))
                
                # API limitlerine takılmamak için kısa bir bekleme (opsiyonel)
                time.sleep(1) 

            except Exception as e:
                self.stdout.write(self.style.ERROR(f"Hata oluştu ({question.id}): {str(e)}"))

        self.stdout.write(self.style.SUCCESS(f"İşlem başarıyla tamamlandı. {count} soru güncellendi."))