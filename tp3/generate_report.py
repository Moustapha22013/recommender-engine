"""
Rapport PDF TP3 MLE413 -- tp3_22013
"""

import json, base64, os, re
from fpdf import FPDF
from fpdf.enums import XPos, YPos

TP3_DIR   = "/home/moustapha/Recommender-Engine/tp3/"
ARIAL_DIR = "/usr/share/fonts/truetype/msttcorefonts/"
MONO_DIR  = "/usr/share/fonts/truetype/liberation/"


def load_nb_outputs(path):
    nb = json.load(open(path))
    result = {}
    for cell in nb['cells']:
        if cell['cell_type'] != 'code':
            continue
        cid = cell.get('id', '')
        texts, images = [], []
        for oi, o in enumerate(cell.get('outputs', [])):
            otype = o.get('output_type', '')
            if otype == 'stream':
                t = ''.join(o.get('text', ''))
                if t.strip():
                    texts.append(t.strip())
            elif otype in ('display_data', 'execute_result'):
                d = o.get('data', {})
                if 'text/plain' in d:
                    v = d['text/plain']
                    if isinstance(v, list): v = ''.join(v)
                    if v.strip() and not v.startswith('<Figure'):
                        texts.append(v.strip())
                if 'image/png' in d:
                    fpath = f"{TP3_DIR}nb_img_{cid}_{oi}.png"
                    open(fpath, 'wb').write(base64.b64decode(d['image/png']))
                    images.append(fpath)
        result[cid] = {'texts': texts, 'images': images}
    return result


def clean(t, maxlen=4000):
    return re.sub(r'\x1b\[[0-9;]*m', '', t).strip()[:maxlen]


# ─── PDF ─────────────────────────────────────────────────────────────────────

class Report(FPDF):
    M  = 25.4   # Word default margins
    LH = 6.5    # 11pt * 1.15

    def __init__(self):
        super().__init__('P', 'mm', 'A4')
        self.set_margins(self.M, self.M, self.M)
        self.set_auto_page_break(True, margin=25.4)
        self.add_font('A',  '',   ARIAL_DIR + 'arial.ttf')
        self.add_font('A',  'B',  ARIAL_DIR + 'arialbd.ttf')
        self.add_font('A',  'I',  ARIAL_DIR + 'ariali.ttf')
        self.add_font('A',  'BI', ARIAL_DIR + 'arialbi.ttf')
        self.add_font('M',  '',   MONO_DIR  + 'LiberationMono-Regular.ttf')
        self.add_page()

    def footer(self):
        self.set_y(-15)
        self.set_font('A', '', 9)
        self.set_text_color(120, 120, 120)
        self.cell(0, 5, str(self.page_no()), align='C')
        self.set_text_color(0, 0, 0)

    # ── layout helpers ───────────────────────────────────────────────────────

    def title_page(self, line1, line2=''):
        """Bold title block, like a Word document heading."""
        self.set_font('A', 'B', 13)
        self.multi_cell(0, 8, line1, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        if line2:
            self.set_font('A', 'B', 12)
            self.cell(0, 7, line2, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(4)

    def section(self, txt):
        self.ln(6)
        self.set_font('A', 'B', 12)
        self.cell(0, 8, txt, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(3)

    def qlabel(self, label):
        """Q1:, Q2:, etc."""
        self.ln(4)
        self.set_font('A', 'B', 11)
        self.cell(0, 7, label, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    def body(self, txt):
        self.set_font('A', '', 11)
        self.multi_cell(0, self.LH, clean(txt))
        self.ln(1)

    def bold(self, txt):
        self.set_font('A', 'B', 11)
        self.multi_cell(0, self.LH, clean(txt))
        self.ln(1)

    def term_desc(self, term, desc):
        """Red bold term then bold description — wraps to next line if needed."""
        self.set_font('A', 'B', 11)
        self.set_text_color(192, 0, 0)
        self.multi_cell(0, self.LH, term, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_text_color(0, 0, 0)
        self.set_font('A', 'B', 11)
        self.multi_cell(0, self.LH, desc)
        self.ln(1)

    def mono(self, txt):
        self.set_font('M', '', 8.5)
        self.set_fill_color(242, 242, 242)
        lines = clean(txt, 5000).split('\n')
        for line in lines[:55]:
            self.cell(0, 5, line[:115], new_x=XPos.LMARGIN, new_y=YPos.NEXT, fill=True)
        if len(lines) > 55:
            self.set_font('A', 'I', 8)
            self.cell(0, 5, f'  ... ({len(lines)-55} lignes supprimees)',
                      new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(2)

    def img(self, path, w=155):
        if path and os.path.exists(path):
            self.ln(1)
            self.image(path, x=self.M, w=w)
            self.ln(3)

    def table_row(self, cells, widths, bold=False, fill=False, fill_color=(210, 210, 210)):
        self.set_font('A', 'B' if bold else '', 10)
        self.set_fill_color(*fill_color)
        for val, w in zip(cells, widths):
            self.cell(w, 7, str(val), border=1, fill=fill, align='C')
        self.ln()


# ─── build ───────────────────────────────────────────────────────────────────

def build(p1, p2):
    pdf = Report()

    # ── Partie 1 ─────────────────────────────────────────────────────────────
    pdf.title_page('TP3 : Donnees implicites et recommandation deep learning',
                   'Dataset Retail Rocket')
    pdf.section('Partie 1 : Manipulation des donnees implicites avec Retail Rocket')

    # Q1
    pdf.qlabel('Q1 :')
    pdf.term_desc('timestamp :', 'Permet de classer les actions dans le bon ordre chronologique et de regrouper les clics faits durant une meme visite.')
    pdf.term_desc('visitorid :', "C'est le profil de l'utilisateur. Il permet de savoir qui s'interesse a quoi.")
    pdf.term_desc('event :', "C'est l'indice qu'il montre l'interet de l'utilisateur pour un produit.")
    pdf.term_desc('itemid :', "C'est l'objet qui a ete vu ou achete. C'est ce que le systeme va devoir suggerer aux autres.")
    pdf.term_desc('transactionid :', 'Permet de savoir quels items ont ete achetes ensemble dans une meme commande.')
    for t in p1.get('q1-code', {}).get('texts', []):
        if 'dtype' in t or 'manquantes' in t:
            pdf.mono(t)

    # Q2
    pdf.qlabel('Q2 :')
    pdf.body("Il y a 3 types d'evenements dans events.csv :")
    for t in p1.get('q2-code', {}).get('texts', []):
        pdf.mono(t)
    for im in p1.get('q2-code', {}).get('images', []):
        pdf.img(im)
    pdf.term_desc('view', '-> signal FAIBLE : regarde le produit, sans plus.')
    pdf.term_desc('addtocart', "-> signal MOYEN : intention d'achat mais peut abandonner.")
    pdf.term_desc('transaction', '-> signal FORT : achat reel, le plus fiable.')

    # Q3
    pdf.qlabel('Q3 :')
    pdf.term_desc('Feedback explicite :', "l'utilisateur note volontairement (ex. 4/5 etoiles).")
    pdf.term_desc('Feedback implicite :', "on observe son comportement sans qu'il note rien.")
    pdf.body(
        "Pourquoi une vue ne vaut pas une note positive ?\n"
        "Un clic peut etre accidentel ou par curiosite, sans intention d'achat.\n"
        "Un produit non vu n'est pas forcement deteste : l'utilisateur ne l'a peut-etre jamais rencontre.\n"
        "10 vues rapides ne valent pas autant qu'un achat unique."
    )

    # Q4
    pdf.qlabel('Q4 :')
    for t in p1.get('q4-code', {}).get('texts', []):
        pdf.mono(t)
    for im in p1.get('q4-code', {}).get('images', []):
        pdf.img(im)
    pdf.body(
        "Les donnees couvrent environ 4,5 mois (mai a septembre 2015).\n"
        "Risque si on ignore l'ordre temporel : utiliser des donnees futures pour predire le passe (data leakage)."
    )

    # Q5
    pdf.qlabel('Q5 :')
    for t in p1.get('q5-code', {}).get('texts', []):
        pdf.mono(t)
    pdf.body(
        "Les vues representent ~97% des evenements. Les achats sont tres rares (~0.8%).\n"
        "C'est normal : la majorite des visiteurs regardent sans acheter."
    )

    # Q6
    pdf.qlabel('Q6 :')
    for t in p1.get('q6-code', {}).get('texts', []):
        pdf.mono(t)
    for im in p1.get('q6-code', {}).get('images', []):
        pdf.img(im)
    pdf.body(
        "La plupart des visiteurs ont tres peu d'interactions (moyenne ~1.9 vues).\n"
        "Quelques utilisateurs tres actifs tirent la moyenne vers le haut.\n"
        "La duree d'activite est souvent courte : visites rapides predominantes."
    )

    # Q7
    pdf.qlabel('Q7 :')
    for t in p1.get('q7-code', {}).get('texts', []):
        pdf.mono(t)
    for im in p1.get('q7-code', {}).get('images', []):
        pdf.img(im)
    pdf.body(
        "Seulement 0.83% des visiteurs ont achete quelque chose.\n"
        "Les acheteurs voient en mediane 2 items (vs 1 pour non-acheteurs)\n"
        "et ajoutent des produits au panier (mediane = 0 pour les non-acheteurs)."
    )

    # Q8
    pdf.qlabel('Q8 :')
    for t in p1.get('q8-code', {}).get('texts', []):
        pdf.mono(t)
    pdf.body(
        "On regroupe tous les evenements d'un utilisateur sur un meme produit.\n"
        "Pour chaque paire (visiteur, item) : nombre de vues, ajouts panier, achats.\n"
        "Resultat : 2 145 179 paires uniques pour 2 756 101 evenements bruts."
    )

    # Q9
    pdf.qlabel('Q9 :')
    pdf.body('Poids choisis : vue = 1 | ajout panier = 5 | achat = 15')
    for t in p1.get('q9-code', {}).get('texts', []):
        pdf.mono(t)
    for im in p1.get('q9-code', {}).get('images', []):
        pdf.img(im)
    pdf.body(
        "Un achat vaut 15x plus qu'une vue : c'est l'action la plus significative.\n"
        "Un ajout panier vaut 5x : montre une intention reelle mais reste incertain."
    )

    # Q10
    pdf.qlabel('Q10 :')
    for t in p1.get('q10-code', {}).get('texts', []):
        pdf.mono(t)
    for im in p1.get('q10-code', {}).get('images', []):
        pdf.img(im)
    pdf.body(
        "Matrice binaire : 1 si interaction, 0 sinon. Simple mais perd l'intensite.\n"
        "Matrice ponderee : score selon le type. Plus riche pour l'apprentissage."
    )

    # Q11
    pdf.qlabel('Q11 :')
    for t in p1.get('q11-code', {}).get('texts', []):
        pdf.mono(t)
    for im in p1.get('q11-code', {}).get('images', []):
        pdf.img(im, w=120)
    pdf.body(
        "Sparsite : 99.9993% -- presque tous les couples (utilisateur, item) ne sont pas observes.\n"
        "Avec 1.4M utilisateurs et 235K produits, personne ne peut voir tout le catalogue."
    )

    # Q12
    pdf.qlabel('Q12 :')
    for im in p1.get('q12-code', {}).get('images', []):
        pdf.img(im)
    for t in p1.get('q12-code', {}).get('texts', []):
        pdf.mono(t)
    pdf.body(
        "Seulement 3 items sont presents dans les 3 tops simultanement.\n"
        "Un produit tres vu peut peu etre achete (bonne vitrine, mauvaise conversion)."
    )

    # Q13
    pdf.qlabel('Q13 :')
    for t in p1.get('q13-code', {}).get('texts', []):
        pdf.mono(t)
    pdf.body(
        "item_properties donne la categorie, le prix et d'autres attributs.\n"
        "category_tree organise les produits en hierarchie.\n"
        "Pour le cold-start : utiliser la categorie du produit pour recommander aux utilisateurs qui aiment cette categorie."
    )

    # Q14
    pdf.qlabel('Q14 :')
    for t in p1.get('q14-code', {}).get('texts', []):
        pdf.mono(t)
    for im in p1.get('q14-code', {}).get('images', []):
        pdf.img(im)
    pdf.body(
        "Split temporel : 80% des evenements les plus anciens = train, 20% les plus recents = test.\n"
        "Un split aleatoire causerait du data leakage : le modele verrait des donnees futures pendant l'entrainement."
    )

    # Q15
    pdf.qlabel('Q15 :')
    for t in p1.get('q15-code', {}).get('texts', []):
        pdf.mono(t)
    pdf.term_desc('Exemple positif fort :', 'couple (user, item) avec achat.')
    pdf.term_desc('Exemple positif moyen :', 'couple avec ajout panier (sans achat).')
    pdf.term_desc('Exemple negatif :', "couple non observe -- mais un item non vu n'est pas forcement deteste.")

    # Q16
    pdf.qlabel('Q16 :')
    pdf.body('Baseline : popularite globale ponderee (vue x1 + panier x5 + achat x15)')
    for t in p1.get('q16-code', {}).get('texts', []):
        pdf.mono(t)

    # Q17
    pdf.qlabel('Q17 :')
    for t in p1.get('q17-code', {}).get('texts', []):
        pdf.mono(t)
    pdf.body(
        "Les 3 visiteurs recoivent les memes produits populaires, avec les items deja vus enleves.\n"
        "Limite : aucune personnalisation -- meme liste pour tout le monde."
    )

    # Q18
    pdf.qlabel('Q18 :')
    pdf.body(
        "1. Convertir les timestamps en dates\n"
        "2. Regrouper par paire (utilisateur, item)\n"
        "3. Encoder les IDs en entiers continus pour les embeddings\n"
        "4. Ponderer les signaux : vue < panier < achat\n"
        "5. Split temporel pour eviter le data leakage\n"
        "6. Filtrer les utilisateurs avec < 5 interactions\n"
        "7. Construire des exemples negatifs par sampling aleatoire"
    )
    for t in p1.get('q18-pipeline', {}).get('texts', []):
        pdf.mono(t)

    # ── Partie 2 ─────────────────────────────────────────────────────────────
    pdf.add_page()
    pdf.section('Partie 2 : Approche deep learning pour la recommandation implicite')

    pdf.qlabel('Q1 :')
    pdf.body(
        "Pour chaque paire (u, i), le modele predit : y^ = P(interaction) entre 0 et 1.\n"
        "Difference vs prediction de note : ici c'est une classification binaire, pas une regression sur un score."
    )

    pdf.qlabel('Q2 :')
    for t in p2.get('q2-code', {}).get('texts', []):
        pdf.mono(t)
    pdf.body(
        "Les visitorid originaux sont non consecutifs (ex. 257597).\n"
        "Les embeddings sont des tables indexees de 0 a N-1, d'ou le besoin d'encodage avec LabelEncoder."
    )

    pdf.qlabel('Q3 :')
    for im in p2.get('q3-viz', {}).get('images', []):
        pdf.img(im, w=150)
    pdf.body(
        "Chaque utilisateur est represente par un vecteur de K nombres (embedding).\n"
        "Idem pour chaque item. K=16 : equilibre entre capacite et risque d'overfitting."
    )

    pdf.qlabel('Q4 :')
    pdf.body(
        "L'architecture NCF (Neural Collaborative Filtering) est composee de :\n\n"
        "1. Deux tables d'embeddings : une pour les utilisateurs et une pour les items.\n"
        "   Chacune transforme un identifiant entier en vecteur de 16 nombres.\n\n"
        "2. Une concatenation des deux vecteurs, ce qui donne un vecteur de 32 dimensions\n"
        "   representant le couple (utilisateur, item).\n\n"
        "3. Trois couches denses successives : Dense(64) avec activation ReLU,\n"
        "   puis Dense(32) avec ReLU, puis Dense(1) sans activation.\n"
        "   Ces couches apprennent les interactions non-lineaires entre les facteurs latents.\n\n"
        "4. Une fonction Sigmoid en sortie qui ramene le resultat entre 0 et 1.\n"
        "   Cette valeur est interpretee comme la probabilite que l'utilisateur\n"
        "   interagisse avec l'item."
    )

    pdf.qlabel('Q5 :')
    pdf.body(
        "Cible binaire : 1 si achat ou ajout panier, 0 pour les negatifs.\n"
        "Choix retenu : cible binaire -- plus simple, convergence fiable."
    )

    pdf.qlabel('Q6 :')
    for t in p2.get('q6-sampling', {}).get('texts', []):
        pdf.mono(t)
    pdf.body(
        "Sans negatifs, le modele predit tout = 1 (inutile).\n"
        "On tire aleatoirement des items jamais vus comme negatifs.\n"
        "Ratio : 4 negatifs pour 1 positif."
    )

    pdf.qlabel('Q7 :')
    for im in p2.get('q7-viz', {}).get('images', []):
        pdf.img(im, w=140)
    pdf.body(
        "Ratio trop faible (1:1) -> frontiere de decision floue.\n"
        "Ratio trop eleve (20:1) -> le modele ignore les positifs.\n"
        "Ratio 4:1 -> bon equilibre."
    )

    pdf.qlabel('Q8 :')
    for im in p2.get('q8-viz', {}).get('images', []):
        pdf.img(im, w=155)
    pdf.body(
        "BCE (Binary Cross-Entropy) : penalise chaque prediction independamment.\n"
        "BPR : compare directement un positif avec un negatif.\n"
        "Choix : BCE -- plus simple et stable."
    )

    pdf.qlabel('Q9 :')
    pdf.body(
        "K=16 | Couches [64,32] | LR=0.005 | Batch=512 | Early stopping patience=3"
    )
    for t in p2.get('q9-train', {}).get('texts', []):
        pdf.mono(t)
    for im in p2.get('q9-plot', {}).get('images', []):
        pdf.img(im, w=150)
    pdf.body("Early stopping declenche a l'epoque 15. Meilleure val_loss : 0.5053")

    pdf.qlabel('Q10 :')
    for t in p2.get('q10-topn', {}).get('texts', []):
        pdf.mono(t)
    pdf.body(
        "1. Prendre tous les items\n"
        "2. Enlever les items deja vus\n"
        "3. Scorer chaque item avec le modele\n"
        "4. Trier et renvoyer les 10 premiers"
    )

    pdf.qlabel('Q11 :')
    for t in p2.get('q11-eval', {}).get('texts', []):
        pdf.mono(t)
    for im in p2.get('q11-eval', {}).get('images', []):
        pdf.img(im, w=140)
    pdf.body(
        "La baseline popularite est plus competitive ici car le NCF numpy n'a pas assez converge.\n"
        "Avec PyTorch/GPU, le NCF surpasserait la baseline pour les utilisateurs avec un historique riche."
    )

    pdf.qlabel('Q12 :')
    for im in p2.get('q12-stats', {}).get('images', []):
        pdf.img(im)
    for t in p2.get('q12-stats', {}).get('texts', []):
        pdf.mono(t)
    pdf.body(
        "Cold-start : nouveaux utilisateurs -> embeddings non converges.\n"
        "Anonymat : un meme utilisateur reel peut avoir plusieurs IDs.\n"
        "Items rares : peu d'interactions -> embedding mal entraine.\n"
        "Cout : entrainement lent sans GPU."
    )

    pdf.qlabel('Q13 :')
    for t in p2.get('q13-hybrid', {}).get('texts', []):
        pdf.mono(t)
    pdf.body(
        "Amelioration : ajouter un embedding de categorie.\n"
        "user_idx -> Emb(16) |\n"
        "item_idx -> Emb(16) | -> Concat(40) -> MLP -> y^\n"
        "cat_idx  -> Emb(8)  |\n\n"
        "837 categories disponibles. Un nouveau produit herite du signal de sa categorie."
    )

    # ── Bonus (sans titre) ───────────────────────────────────────────────────
    import json as _json
    ev = _json.load(open(TP3_DIR + 'eval_results.json'))
    bp = ev['baseline']   # baseline metrics
    nc = ev['ncf']        # ncf metrics

    pdf.add_page()

    # Q1
    pdf.qlabel('Q1 :')
    pdf.body(
        "Pour chaque utilisateur de test, on prend ses vrais achats comme reference.\n"
        "On genere un Top-K en excluant les items deja vus, puis on verifie si les\n"
        "vrais achats apparaissent dedans. (500 users, K = 5, 10, 20)"
    )

    # Q2
    pdf.qlabel('Q2 :')
    pdf.body("Un 'hit' = au moins 1 vrai achat dans le Top-K recommande.")
    pdf.ln(1)
    col_w = [55, 30, 30, 30]
    pdf.table_row(['Modele', 'HR@5', 'HR@10', 'HR@20'],
                  col_w, bold=True, fill=True, fill_color=(210, 210, 210))
    pdf.table_row(['NCF (K=16)',
                   str(nc['5']['hr']), str(nc['10']['hr']), str(nc['20']['hr'])],
                  col_w, fill=True, fill_color=(245, 245, 245))
    pdf.table_row(['Baseline',
                   str(bp['5']['hr']), str(bp['10']['hr']), str(bp['20']['hr'])],
                  col_w, fill=True, fill_color=(255, 255, 255))
    pdf.ln(4)

    # Q3
    pdf.qlabel('Q3 :')
    col_w2 = [55, 25, 25, 25, 25]
    pdf.table_row(['Modele', 'P@5', 'P@10', 'P@20', 'R@10'],
                  col_w2, bold=True, fill=True, fill_color=(210, 210, 210))
    pdf.table_row(['Baseline',
                   str(bp['5']['p']), str(bp['10']['p']), str(bp['20']['p']),
                   str(bp['10']['r'])],
                  col_w2, fill=True, fill_color=(245, 245, 245))
    pdf.ln(2)
    pdf.img(TP3_DIR + 'fig_bonus_q3.png', w=155)
    pdf.body("Le Recall@K est plus pertinent : il mesure combien de vrais achats ont ete captures. Ne pas les manquer est plus important qu'avoir une liste courte tres precise.")

    # Q4
    pdf.qlabel('Q4 :')
    col_w = [55, 40, 40, 40]
    pdf.table_row(['Modele', 'MAP@5', 'MAP@10', 'MAP@20'],
                  col_w, bold=True, fill=True, fill_color=(210, 210, 210))
    pdf.table_row(['Baseline',
                   str(bp['5']['map']), str(bp['10']['map']), str(bp['20']['map'])],
                  col_w, fill=True, fill_color=(245, 245, 245))
    pdf.ln(2)
    pdf.img(TP3_DIR + 'fig_bonus_q4.png', w=100)
    pdf.body("MAP@K penalise un bon item en position 9 plus qu'en position 1 : l'ordre dans la liste compte.")

    # Q5
    pdf.qlabel('Q5 :')
    col_w = [55, 40, 40, 40]
    pdf.table_row(['Modele', 'NDCG@5', 'NDCG@10', 'NDCG@20'],
                  col_w, bold=True, fill=True, fill_color=(210, 210, 210))
    pdf.table_row(['Baseline',
                   str(bp['5']['ndcg']), str(bp['10']['ndcg']), str(bp['20']['ndcg'])],
                  col_w, fill=True, fill_color=(245, 245, 245))
    pdf.ln(2)
    pdf.img(TP3_DIR + 'fig_bonus_q5.png', w=100)
    pdf.body("NDCG est plus informative quand l'ordre compte : un achat en position 1 vaut plus qu'en position 10. Precision@K traite tous les rangs de facon egale.")

    # Q6
    pdf.qlabel('Q6 :')
    col_w3 = [18, 22, 22, 22, 22, 22, 17]
    pdf.table_row(['K', 'HR', 'Precision', 'Recall', 'MAP', 'NDCG', 'Modele'],
                  col_w3, bold=True, fill=True, fill_color=(210, 210, 210))
    for i, K in enumerate(['5', '10', '20']):
        b = bp[K]
        fc = (245, 245, 245) if i % 2 == 0 else (255, 255, 255)
        pdf.table_row([K, b['hr'], b['p'], b['r'], b['map'], b['ndcg'], 'Baseline'],
                      col_w3, fill=True, fill_color=fc)
    pdf.ln(2)
    pdf.img(TP3_DIR + 'fig_bonus_q6.png', w=155)
    pdf.body(
        "K=5 : tres precis, peu de chances de hit.\n"
        "K=10 : bon equilibre, HR passe de 0.007 a 0.028.\n"
        "K=20 : HR maximum mais moins de precision."
    )

    out = TP3_DIR + 'tp3_22013.pdf'
    pdf.output(out)
    print(f'OK -> {out}')


if __name__ == '__main__':
    p1 = load_nb_outputs(TP3_DIR + 'tp3_22013_part1.ipynb')
    p2 = load_nb_outputs(TP3_DIR + 'tp3_22013_part2.ipynb')
    build(p1, p2)
