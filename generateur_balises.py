import random
from shapely.geometry import Polygon, Point, ShapelyPoint
from shapely import ShapelyPoint
import math

def get_random_point_in_polygon(poly):
     minx, miny, maxx, maxy = poly.bounds
     while True:
         p = Point(random.uniform(minx, maxx), random.uniform(miny, maxy))
         if poly.contains(p):
             return p
            
p = Polygon([(300, 0), (150, 320), (-50, 180), (-1,80)])
point_in_poly = get_random_point_in_polygon(p)
print(point_in_poly)
print(get_random_point_in_polygon(p))
print(get_random_point_in_polygon(p))
print(get_random_point_in_polygon(p))
print(get_random_point_in_polygon(p))
print(get_random_point_in_polygon(p))
print(get_random_point_in_polygon(p))
print(get_random_point_in_polygon(p))
print(get_random_point_in_polygon(p))
print(get_random_point_in_polygon(p))



# ENCORE EN DEV 

def generer_sommets_secteur(nb_sommets=5, echelle=5.5, rayon_max_nm=35.5):
    centre_x, centre_y = 150.0, 160.0
    rayon_max = rayon_max_nm * echelle  # cad diamètre max 390 = 71 NM * 5.5
    rayon_min = rayon_max * 0.65

    sommets = []
    pas_angle = (2 * math.pi) / nb_sommets
    for i in range(nb_sommets):
        #angle = i * pas_angle + random.uniform(-0.2 * pas_angle, 0.2 * pas_angle)
        r = random.uniform(rayon_min, rayon_max)
        #x = round(centre_x + r * math.cos(angle), 1)
        #y = round(centre_y + r * math.sin(angle), 1)
        sommets.append((x, y))

    return sommets


def get_random_point_in_polygon(poly, points_existants, marge_bord=25.0, dist_min=35.0):
    minx, miny, maxx, maxy = poly.bounds
    for _ in range(10):
        p = Point(random.uniform(minx, maxx), random.uniform(miny, maxy))
        if (poly.contains(p)):
            return p
    return None

def generer_donnees_secteur(sommets=None, nb_entree_sortie=5, nb_internes=9):
    pass
    '''
    if sommets is None:
        sommets = generer_sommets_secteur()

    poly = Polygon(sommets)
    balises_secteur = []
    points_places = []
