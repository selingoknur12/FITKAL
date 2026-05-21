import flet as ft
import os
from model_handler import FoodModelHandler
import tempfile
import shutil

def main(page: ft.Page):
    page.title = "CalorieCam - Akıllı Yemek Analizi"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.window_width = 400
    page.window_height = 800
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.scroll = ft.ScrollMode.AUTO

    # Model handler'ı başlat
    model_handler = FoodModelHandler()

    # UI Bileşenleri
    image_display = ft.Image(
        src="https://via.placeholder.com/300x300.png?text=Yemek+Fotoğrafı+Yükleyin",
        width=300,
        height=300,
        fit=ft.ImageFit.CONTAIN,
        border_radius=ft.border_radius.all(10),
    )

    result_title = ft.Text("Sonuçlar", size=24, weight=ft.FontWeight.BOLD, visible=False)
    food_name_text = ft.Text("", size=20, weight=ft.FontWeight.W_500)
    calorie_text = ft.Text("", size=18, color=ft.colors.ORANGE_800)
    confidence_text = ft.Text("", size=14, italic=True, color=ft.colors.GREY_600)
    
    loading_ring = ft.ProgressRing(visible=False)

    # Porsiyon ve Sonuçlar
    portion_slider = ft.Slider(
        min=0.5, max=3.0, divisions=5, label="{value} Porsiyon",
        value=1.0, on_change=lambda e: update_calories(e.control.value),
        visible=False
    )
    portion_text = ft.Text("Porsiyon Seçimi: 1.0", visible=False)

    results_container = ft.Column(
        [
            result_title,
            food_name_text,
            portion_text,
            portion_slider,
            calorie_text,
            confidence_text,
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        spacing=10,
        visible=False
    )

    current_base_calories = 0

    def update_calories(portion):
        portion_text.value = f"Porsiyon Seçimi: {portion:.1f}"
        total_calories = int(current_base_calories * portion)
        calorie_text.value = f"Toplam Tahmini Kalori: {total_calories} kcal"
        page.update()

    def on_file_result(e: ft.FilePickerResultEvent):
        nonlocal current_base_calories
        if e.files:
            loading_ring.visible = True
            results_container.visible = False
            page.update()

            # Seçilen dosyayı al
            selected_file = e.files[0]
            
            # Görüntüyü göster
            image_display.src = selected_file.path
            
            # Analiz yap
            result = model_handler.predict_food(selected_file.path)
            
            loading_ring.visible = False
            
            if result["success"]:
                current_base_calories = result['calories_per_100g']
                food_name_text.value = f"Tahmin: {result['food_name']}"
                
                # Başlangıçta 1 porsiyon hesapla
                update_calories(1.0)
                portion_slider.value = 1.0
                
                results_container.visible = True
                result_title.visible = True
                portion_slider.visible = True
                portion_text.visible = True
            else:
                food_name_text.value = "Hata oluştu"
                calorie_text.value = result.get("error", "Bilinmeyen hata")
                results_container.visible = True
                portion_slider.visible = False
                portion_text.visible = False

            page.update()

    file_picker = ft.FilePicker(on_result=on_file_result)
    page.overlay.append(file_picker)

    # Ana Sayfa Tasarımı
    page.add(
        ft.Container(
            content=ft.Column(
                [
                    ft.Text("CalorieCam", size=32, weight=ft.FontWeight.BOLD, color=ft.colors.GREEN_700),
                    ft.Text("Yemeğinizin fotoğrafını çekin veya yükleyin", size=14, color=ft.colors.GREY_700),
                    ft.Divider(height=20, color=ft.colors.TRANSPARENT),
                    image_display,
                    ft.Divider(height=20, color=ft.colors.TRANSPARENT),
                    ft.Row(
                        [
                            ft.ElevatedButton(
                                "Fotoğraf Seç",
                                icon=ft.icons.IMAGE_SEARCH,
                                on_click=lambda _: file_picker.pick_files(
                                    allow_multiple=False,
                                    allowed_extensions=["png", "jpg", "jpeg"]
                                ),
                                style=ft.ButtonStyle(
                                    color=ft.colors.WHITE,
                                    bgcolor=ft.colors.GREEN_600,
                                    padding=20
                                )
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.CENTER
                    ),
                    ft.Divider(height=20, color=ft.colors.TRANSPARENT),
                    loading_ring,
                    results_container,
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=30,
        )
    )

if __name__ == "__main__":
    ft.app(target=main)
