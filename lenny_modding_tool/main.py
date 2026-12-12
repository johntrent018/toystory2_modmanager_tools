import os, sys
import json
import tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk
from PIL import Image, ImageTk, ImageEnhance

def resource_path(relative_path):
    """ Calcule le chemin absolu vers la ressource, nécessaire pour PyInstaller """
    try:
        # PyInstaller crée un dossier temporaire et stocke le chemin dans _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        # Si exécuté normalement avec Python, on garde le chemin d'origine
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)

APPEARANCE_MODE = "Dark"
COLOR_THEME = "blue"
THEMES_FILE = "themes.json"

# Liste mise à jour avec les binoculars gauche et droit séparés
PARTS = [
    "body", 
    "feet", 
    "left_binoculars",
    "right_binoculars",
    "button", 
    "wheel", 
    "left_bumper", 
    "right_bumper", 
    "floor"
]

ctk.set_appearance_mode(APPEARANCE_MODE)
ctk.set_default_color_theme(COLOR_THEME)

def apply_hsl_to_layer(img, h, s, l):
    """Modifie la couleur d'un calque transparent."""
    if img.getbbox() is None:
        return img
    
    alpha = img.getchannel('A')
    rgb_img = img.convert('RGB')
    
    # 1. Ajustement de la Teinte
    hsv_img = rgb_img.convert('HSV')
    h_ch, s_ch, v_ch = hsv_img.split()
    if h != 0:
        h_ch = h_ch.point(lambda p: (p + int(h * 255 / 360)) % 256)
    rgb_img = Image.merge('HSV', (h_ch, s_ch, v_ch)).convert('RGB')
    
    # 2. Saturation et 3. Luminosité
    if s != 100:
        rgb_img = ImageEnhance.Color(rgb_img).enhance(s / 100.0)
    if l != 100:
        rgb_img = ImageEnhance.Brightness(rgb_img).enhance(l / 100.0)
        
    result = rgb_img.convert('RGBA')
    result.putalpha(alpha)
    return result

def save_output_bmp(img_final, target_dir):
    """Découpe l'image et l'exporte en tex01 et tex02."""
    full_rgb = img_final.convert("RGB")

    # tex01.bmp (256x256)
    tex01 = full_rgb.crop((0, 0, 256, 256))
    
    # tex02.bmp (128x256) avec remplissage #182028
    tex02 = Image.new("RGB", (128, 256), "#182028")
    remaining = full_rgb.crop((256, 0, 320, 256))
    tex02.paste(remaining, (0, 0))

    tex01.save(os.path.join(target_dir, "tex01.bmp"), "BMP")
    tex02.save(os.path.join(target_dir, "tex02.bmp"), "BMP")

class CollapsibleFrame(ctk.CTkFrame):
    
    def __init__(self, parent, title, **kwargs):
        super().__init__(parent, **kwargs)
        self.grid_columnconfigure(0, weight=1)
        self.is_open = True
        
        self.toggle_btn = ctk.CTkButton(
            self, text=f"▼  {title}", anchor="w", 
            fg_color="#2b2b2b", hover_color="#3a7ebf",
            font=ctk.CTkFont(size=12, weight="bold"), command=self.toggle
        )
        self.toggle_btn.grid(row=0, column=0, sticky="ew", padx=2, pady=2)
        
        self.sub_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.sub_frame.grid(row=1, column=0, sticky="nsew", padx=5, pady=5)
        self.sub_frame.grid_columnconfigure(1, weight=1)

    def toggle(self):
        if self.is_open:
            self.sub_frame.grid_forget()
            self.toggle_btn.configure(text=self.toggle_btn.cget("text").replace("▼", "►"))
            self.is_open = False
        else:
            self.sub_frame.grid(row=1, column=0, sticky="nsew", padx=5, pady=5)
            self.toggle_btn.configure(text=self.toggle_btn.cget("text").replace("►", "▼"))
            self.is_open = True

class LennyModderApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Toy Story 2 - Lenny Texture Modder Pro")
        self.geometry("980x750")
        self.minsize(920, 650)

        self.images_orig = {}
        self.hsl_values = {p: [0, 100, 100] for p in PARTS}
        self.sliders = {p: {} for p in PARTS}
        self.entries = {p: {} for p in PARTS}
        
        # Variables de liaisons (Liaison Button & Wheel ajoutée)
        self.link_binoculars_var = tk.BooleanVar(value=False)
        self.link_bumpers_var = tk.BooleanVar(value=False)
        self.link_btn_wheel_var = tk.BooleanVar(value=False)
        
        if os.path.exists(THEMES_FILE):
            try:
                with open(THEMES_FILE, "r") as f: self.themes = json.load(f)
            except: self.themes = {}
        else: self.themes = {}

        self.load_images()
        self.setup_ui()
        self.update_preview()
        self.after(200, self.apply_window_icon)

    def load_images(self):
        base_path = resource_path(os.path.join("assets", "fullLenny.bmp"))
        try:
            self.img_base = Image.open(base_path).convert("RGBA")
            for p in PARTS:
                path = resource_path(os.path.join("assets", f"{p}.png"))
                if os.path.exists(path):
                    self.images_orig[p] = Image.open(path).convert("RGBA")
                else:
                    self.images_orig[p] = Image.new("RGBA", self.img_base.size, (0, 0, 0, 0))
        except Exception as e:
            messagebox.showerror("Error", f"Missing base files: {e}")
            self.destroy()

    def setup_ui(self):
        self.grid_columnconfigure(0, weight=0, minsize=520)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Panel Gauche (Aperçu + Gestion Globale Thèmes)
        left = ctk.CTkFrame(self, width=520, corner_radius=15)
        left.grid(row=0, column=0, padx=15, pady=15, sticky="nsew")
        left.grid_propagate(False)
        left.grid_rowconfigure(0, weight=1)
        left.grid_columnconfigure(0, weight=1)

        self.preview_label = ctk.CTkLabel(left, text="", width=480, height=384)
        self.preview_label.grid(row=0, column=0, padx=20, pady=10)

        # Zone Thèmes globale
        theme_main_frame = ctk.CTkFrame(left, corner_radius=10, fg_color="transparent")
        theme_main_frame.grid(row=1, column=0, padx=20, pady=(0, 5), sticky="ew")
        theme_main_frame.grid_columnconfigure(0, weight=1)

        # Nouveau bouton de création tout en haut à gauche
        btn_create_theme = ctk.CTkButton(theme_main_frame, text="+ Create New Theme", fg_color="#27ae60", hover_color="#219152", command=self.create_theme)
        btn_create_theme.grid(row=0, column=0, padx=5, pady=(0, 8), sticky="w")

        # Ligne d'action pour le thème sélectionné
        t_action_frame = ctk.CTkFrame(theme_main_frame, fg_color="transparent")
        t_action_frame.grid(row=1, column=0, sticky="ew")
        t_action_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(t_action_frame, text="Theme:").grid(row=0, column=0, padx=5)
        init_val = list(self.themes.keys()) if self.themes else ["No saved themes"]
        self.dropdown = ctk.CTkOptionMenu(t_action_frame, values=init_val, command=self.load_theme)
        self.dropdown.grid(row=0, column=1, padx=5, sticky="ew")
        if not self.themes: self.dropdown.set("Select a theme")
        
        # Le bouton "Save" sert maintenant de bouton d'update de valeurs
        ctk.CTkButton(t_action_frame, text="Save (Update)", width=60, command=self.update_existing_theme).grid(row=0, column=2, padx=2)
        ctk.CTkButton(t_action_frame, text="Rename", width=60, fg_color="#e67e22", command=self.rename_theme).grid(row=0, column=3, padx=2)
        ctk.CTkButton(t_action_frame, text="Delete", width=60, fg_color="#A12a2a", command=self.delete_theme).grid(row=0, column=4, padx=2)

        ctk.CTkButton(left, text="Download Textures (.BMP)", font=ctk.CTkFont(size=14, weight="bold"), height=40, command=self.export).grid(row=2, column=0, padx=20, pady=15, sticky="ew")

        # Panel Droite (Sliders défilants)
        right = ctk.CTkFrame(self, width=440, corner_radius=15)
        right.grid(row=0, column=1, padx=(0, 15), pady=15, sticky="nsew")
        right.grid_propagate(False)
        
        scroll = ctk.CTkScrollableFrame(right, label_text="PART CUSTOMIZATION PANEL")
        scroll.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(0, weight=1)

        for p in PARTS:
            # Insertion des cases à cocher stratégiquement placées au dessus des groupes
            if p == "left_binoculars":
                chk1 = ctk.CTkCheckBox(scroll, text="Link Left & Right Binoculars", variable=self.link_binoculars_var)
                chk1.pack(fill="x", padx=10, pady=(5, 0))
            elif p == "button":
                chk2 = ctk.CTkCheckBox(scroll, text="Link Button & Wheel", variable=self.link_btn_wheel_var)
                chk2.pack(fill="x", padx=10, pady=(5, 0))
            elif p == "left_bumper":
                chk3 = ctk.CTkCheckBox(scroll, text="Link Left & Right Bumpers", variable=self.link_bumpers_var)
                chk3.pack(fill="x", padx=10, pady=(5, 0))

            c_frame = CollapsibleFrame(scroll, title=p.replace("_", " ").upper())
            c_frame.pack(fill="x", padx=5, pady=5)
            f = c_frame.sub_frame

            slider_config = [("Hue", 0, 360, 0), ("Satur.", 1, 200, 100), ("Light.", 2, 200, 100)]
            for r, (l_text, idx, max_v, def_v) in enumerate(slider_config, start=1):
                ctk.CTkLabel(f, text=l_text, width=45, anchor="w").grid(row=r, column=0, padx=(10, 0), sticky="w")
                
                s = ctk.CTkSlider(f, from_=0, to=max_v, number_of_steps=max_v, command=lambda v, part=p, i=idx: self.update_from_slider(part, i, v))
                s.set(def_v)
                s.grid(row=r, column=1, padx=10, pady=2, sticky="ew")
                self.sliders[p][idx] = s

                e = ctk.CTkEntry(f, width=45, height=20, font=ctk.CTkFont(size=11))
                e.insert(0, str(def_v))
                e.grid(row=r, column=2, padx=(0, 10), pady=2)
                e.bind("<Return>", lambda event, part=p, i=idx, m=max_v: self.update_from_entry(part, i, m))
                self.entries[p][idx] = e

    def get_linked_parts(self, part):
        if self.link_binoculars_var.get() and part in ["left_binoculars", "right_binoculars"]:
            return ["left_binoculars", "right_binoculars"]
        if self.link_bumpers_var.get() and part in ["left_bumper", "right_bumper"]:
            return ["left_bumper", "right_bumper"]
        if self.link_btn_wheel_var.get() and part in ["button", "wheel"]:
            return ["button", "wheel"]
        return [part]

    def update_from_slider(self, part, idx, value):
        val = int(value)
        for p in self.get_linked_parts(part):
            self.hsl_values[p][idx] = val
            self.entries[p][idx].delete(0, tk.END)
            self.entries[p][idx].insert(0, str(val))
            self.sliders[p][idx].set(val)
        self.update_preview()

    def update_from_entry(self, part, idx, max_val):
        try:
            val = int(self.entries[part][idx].get())
            val = max(0, min(val, max_val))
        except ValueError:
            val = self.hsl_values[part][idx]

        for p in self.get_linked_parts(part):
            self.entries[p][idx].delete(0, tk.END)
            self.entries[p][idx].insert(0, str(val))
            self.hsl_values[p][idx] = val
            self.sliders[p][idx].set(val)
        self.update_preview()

    def update_preview(self):
        final_img = self.img_base.copy()
        for p in PARTS:
            h, s, l = self.hsl_values[p]
            layer = apply_hsl_to_layer(self.images_orig[p], h, s, l)
            final_img = Image.alpha_composite(final_img, layer)
        
        self.current_composed_img = final_img
        self.ctk_image = ctk.CTkImage(light_image=final_img, dark_image=final_img, size=(480, 384))
        self.preview_label.configure(image=self.ctk_image)

    def create_theme(self):
        dialog = ctk.CTkInputDialog(text="Enter unique name for the theme:", title="Create Theme")
        name = dialog.get_input()
        if name and name.strip():
            name = name.strip()
            self.themes[name] = {p: list(self.hsl_values[p]) for p in PARTS}
            with open(THEMES_FILE, "w") as f: json.dump(self.themes, f, indent=4)
            self.dropdown.configure(values=list(self.themes.keys()))
            self.dropdown.set(name)

    def update_existing_theme(self):
        choice = self.dropdown.get()
        if choice in self.themes:
            self.themes[choice] = {p: list(self.hsl_values[p]) for p in PARTS}
            with open(THEMES_FILE, "w") as f: json.dump(self.themes, f, indent=4)
            messagebox.showinfo("Theme Updated", f"Theme '{choice}' successfully updated with current values.")

    def load_theme(self, choice):
        if choice in self.themes:
            for p in PARTS:
                if p in self.themes[choice]:
                    self.hsl_values[p] = list(self.themes[choice][p])
                    for idx in range(3):
                        val = self.hsl_values[p][idx]
                        self.sliders[p][idx].set(val)
                        self.entries[p][idx].delete(0, tk.END)
                        self.entries[p][idx].insert(0, str(val))
            self.update_preview()

    def rename_theme(self):
        choice = self.dropdown.get()
        if choice in self.themes:
            dialog = ctk.CTkInputDialog(text=f"Rename '{choice}' to:", title="Rename")
            new_name = dialog.get_input()
            if new_name and new_name.strip():
                new_name = new_name.strip()
                self.themes[new_name] = self.themes.pop(choice)
                with open(THEMES_FILE, "w") as f: json.dump(self.themes, f, indent=4)
                self.dropdown.configure(values=list(self.themes.keys()))
                self.dropdown.set(new_name)

    def delete_theme(self):
        choice = self.dropdown.get()
        if choice in self.themes and messagebox.askyesno("Delete", f"Delete '{choice}'?"):
            del self.themes[choice]
            with open(THEMES_FILE, "w") as f: json.dump(self.themes, f, indent=4)
            new_v = list(self.themes.keys()) if self.themes else ["No saved themes"]
            self.dropdown.configure(values=new_v)
            self.dropdown.set(new_v[0] if self.themes else "Select a theme")

    def export(self):
        if self.current_composed_img is None: return
        target_dir = filedialog.askdirectory(title="Export Folder")
        if target_dir:
            save_output_bmp(self.current_composed_img, target_dir)
            messagebox.showinfo("Success", f"Exported tex01.bmp & tex02.bmp to:\n{target_dir}")

    def apply_window_icon(self):
        try:
            icon_ico = resource_path(os.path.join("assets", "ts2.ico"))
            icon_png = resource_path(os.path.join("assets", "ts2.png"))
            if os.path.exists(icon_ico): self.iconbitmap(icon_ico)
            if os.path.exists(icon_png):
                img = Image.open(icon_png)
                photo = ImageTk.PhotoImage(img)
                self.wm_iconphoto(False, photo)
                self._icon_reference = photo
        except Exception as e: print(f"Icon error: {e}")

if __name__ == "__main__":
    app = LennyModderApp()
    app.mainloop()