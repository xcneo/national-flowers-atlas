"""Official national plant emblems other than flowers.

Baseline: Lim, Tan & Tan, Official Biological Emblems of the World (NUS, 2013),
Appendix 1, compiled from government replies and official pages.

Later instruments checked for this release:
- Canada maple proclamation, SI/96-36
- United States oak, 36 U.S.C. section 305
- Paraguay lapacho, Law 4631
- Paraguay mbokaja, Law 7380
- Portugal cork oak, Assembly Resolution 15/2012
"""

LIM = {
    "title": "Lim, Tan & Tan, Official Biological Emblems of the World (NUS, 2013)",
    "url": "https://www.science.nus.edu.sg/wp-content/uploads/sites/11/2024/02/bioemblems_world.pdf",
    "kind": "scholarly compilation of government replies",
}


def emblem(iso3, kind, common, scientific, rank="species", adopted=None, source=None, notes="", wiki=None):
    return {
        "iso3": iso3,
        "kind": kind,
        "common": common,
        "scientific": scientific,
        "rank": rank,
        "adopted": adopted,
        "source": source or LIM,
        "notes": notes,
        "wikipedia": wiki,
    }


PLANTS = [
    emblem("ATG", "fruit", "Antiguan black pineapple", "Ananas comosus", notes="The 2013 compilation records a cultivar, Moris."),
    emblem("ATG", "tree", "Whitewood", "Bucida buceras", wiki="https://en.wikipedia.org/wiki/Bucida_buceras"),
    emblem("ARG", "tree", "Ceibo", "Erythrina crista-galli", adopted="23 December 1942", notes="The same tree is also the national flower.", wiki="https://en.wikipedia.org/wiki/Erythrina_crista-galli"),
    emblem("BHS", "tree", "Lignum vitae", "Guaiacum sanctum", adopted="1973 or 1974", wiki="https://en.wikipedia.org/wiki/Guaiacum_sanctum"),
    emblem("BGD", "fruit", "Jackfruit", "Artocarpus heterophyllus", notes="The 2013 compilation marks the scientific identity as probable.", wiki="https://en.wikipedia.org/wiki/Jackfruit"),
    emblem("BLZ", "tree", "Mahogany", "Swietenia macrophylla", adopted="before August 1981", wiki="https://en.wikipedia.org/wiki/Swietenia_macrophylla"),
    emblem("BTN", "tree", "Cypress", "Cupressus torulosa", notes="The 2013 compilation records Cupressus torulosa. Some popular lists instead name Cupressus cashmeriana.", wiki="https://en.wikipedia.org/wiki/Cupressus_torulosa"),
    emblem("BRA", "tree", "Pau-Brasil", "Caesalpinia echinata", adopted="7 December 1978", notes="Kew's checklist now treats this tree as Paubrasilia echinata.", wiki="https://en.wikipedia.org/wiki/Paubrasilia_echinata"),
    emblem("KHM", "fruit", "Chicken-egg banana", "Musa acuminata", adopted="21 March 2005", notes="Declared as Musa aromatica. The 2013 compilation identifies it as Musa acuminata."),
    emblem("KHM", "tree", "Sugar palm", "Borassus flabellifer", adopted="21 March 2005", wiki="https://en.wikipedia.org/wiki/Borassus_flabellifer"),
    emblem("CAN", "tree", "Maple", "Acer", rank="genus", adopted="25 April 1996", source={"title": "Proclamation Designating the Maple Tree as National Arboreal Emblem of Canada, SI/96-36", "url": "https://laws-lois.justice.gc.ca/eng/regulations/SI-96-36/FullText.html", "kind": "royal proclamation"}, notes="The proclamation names the maple tree, genus Acer, not a single species.", wiki="https://en.wikipedia.org/wiki/Maple"),
    emblem("COL", "tree", "Quindio wax palm", "Ceroxylon quindiuense", adopted="1985", wiki="https://en.wikipedia.org/wiki/Ceroxylon_quindiuense"),
    emblem("CRI", "tree", "Guanacaste", "Enterolobium cyclocarpum", adopted="31 August 1959", wiki="https://en.wikipedia.org/wiki/Enterolobium_cyclocarpum"),
    emblem("CUB", "tree", "Royal palm", "Roystonea regia", adopted="1983", wiki="https://en.wikipedia.org/wiki/Roystonea_regia"),
    emblem("CYP", "tree", "Golden oak", "Quercus alnifolia", adopted="1 February 2006", wiki="https://en.wikipedia.org/wiki/Quercus_alnifolia"),
    emblem("DOM", "tree", "West Indian mahogany", "Swietenia mahagoni", adopted="12 July 2011", notes="Named national tree when the mahogany flower was replaced as national flower.", wiki="https://en.wikipedia.org/wiki/Swietenia_mahagoni"),
    emblem("ECU", "tree", "Cinchona", "Cinchona", rank="genus", wiki="https://en.wikipedia.org/wiki/Cinchona"),
    emblem("SLV", "tree", "Balsam tree", "Myroxylon balsamum", adopted="26 July 1939", wiki="https://en.wikipedia.org/wiki/Myroxylon_balsamum"),
    emblem("FIN", "tree", "Silver birch", "Betula pendula", adopted="1988", wiki="https://en.wikipedia.org/wiki/Betula_pendula"),
    emblem("GAB", "plant", "Iboga", "Tabernanthe iboga", wiki="https://en.wikipedia.org/wiki/Tabernanthe_iboga"),
    emblem("GMB", "plant", "Silk cotton tree", "Ceiba pentandra", notes="Recorded as a biological emblem rather than under the title national tree.", wiki="https://en.wikipedia.org/wiki/Ceiba_pentandra"),
    emblem("GRC", "tree", "Olive", "Olea", rank="genus", wiki="https://en.wikipedia.org/wiki/Olive"),
    emblem("GRD", "crop", "Nutmeg", "Myristica fragrans", wiki="https://en.wikipedia.org/wiki/Nutmeg"),
    emblem("GTM", "tree", "Ceiba", "Ceiba pentandra", adopted="8 March 1955", wiki="https://en.wikipedia.org/wiki/Ceiba_pentandra"),
    emblem("HND", "tree", "Ocote pine", "Pinus oocarpa", adopted="4 February 1927", wiki="https://en.wikipedia.org/wiki/Pinus_oocarpa"),
    emblem("IND", "fruit", "Mango", "Mangifera indica", wiki="https://en.wikipedia.org/wiki/Mangifera_indica"),
    emblem("IND", "tree", "Banyan", "Ficus benghalensis", wiki="https://en.wikipedia.org/wiki/Ficus_benghalensis"),
    emblem("JAM", "fruit", "Ackee", "Blighia sapida", adopted="28 March 1962", wiki="https://en.wikipedia.org/wiki/Ackee"),
    emblem("JAM", "tree", "Blue mahoe", "Talipariti elatum", adopted="28 March 1962", notes="Declared as Hibiscus elatus. The 2013 compilation uses Talipariti elatum.", wiki="https://en.wikipedia.org/wiki/Talipariti_elatum"),
    emblem("LVA", "tree", "Pedunculate oak", "Quercus robur", wiki="https://en.wikipedia.org/wiki/Quercus_robur"),
    emblem("LVA", "tree", "Small-leaved lime", "Tilia cordata", wiki="https://en.wikipedia.org/wiki/Tilia_cordata"),
    emblem("LBN", "tree", "Cedar of Lebanon", "Cedrus libani", adopted="1943", wiki="https://en.wikipedia.org/wiki/Cedrus_libani"),
    emblem("MDG", "crop", "Rice", "Oryza glaberrima", adopted="1993", notes="The 2013 compilation records African rice, Oryza glaberrima."),
    emblem("MDG", "tree", "Traveller's tree", "Ravenala madagascariensis", adopted="1993", wiki="https://en.wikipedia.org/wiki/Ravenala"),
    emblem("MDV", "tree", "Coconut palm", "Cocos nucifera", adopted="25 July 1985", wiki="https://en.wikipedia.org/wiki/Coconut"),
    emblem("MLT", "tree", "Sandarac", "Tetraclinis articulata", adopted="16 January 1992", wiki="https://en.wikipedia.org/wiki/Tetraclinis"),
    emblem("MEX", "tree", "Ahuehuete", "Taxodium mucronatum", adopted="1921", notes="Declared as Taxodium mucronatum. The 2013 compilation gives the current name as Taxodium huegelii.", wiki="https://en.wikipedia.org/wiki/Taxodium_mucronatum"),
    emblem("MMR", "tree", "Teak", "Tectona grandis", adopted="18 December 2008", wiki="https://en.wikipedia.org/wiki/Tectona_grandis"),
    emblem("NIC", "tree", "Madrono", "Calycophyllum candidissimum", adopted="23 August 1971", wiki="https://en.wikipedia.org/wiki/Calycophyllum_candidissimum"),
    emblem("PAK", "tree", "Deodar", "Cedrus deodara", wiki="https://en.wikipedia.org/wiki/Cedrus_deodara"),
    emblem("PAN", "tree", "Panama tree", "Sterculia apetala", adopted="26 November 1969", wiki="https://en.wikipedia.org/wiki/Sterculia_apetala"),
    emblem("PER", "tree", "Quina", "Cinchona officinalis", wiki="https://en.wikipedia.org/wiki/Cinchona_officinalis"),
    emblem("PHL", "tree", "Narra", "Pterocarpus indicus", adopted="1 February 1934", wiki="https://en.wikipedia.org/wiki/Pterocarpus_indicus"),
    emblem("LCA", "plant", "Bamboo", "Bambuseae", rank="group", notes="Recorded as bamboo, tribe Bambuseae. No single species was confirmed."),
    emblem("LCA", "tree", "Calabash", "Crescentia cujete", notes="The 2013 compilation marks the scientific identity as probable.", wiki="https://en.wikipedia.org/wiki/Crescentia_cujete"),
    emblem("SEN", "plant", "Baobab", "Adansonia", rank="genus", notes="Recorded as a plant emblem. The 2013 compilation marks the genus as probable.", wiki="https://en.wikipedia.org/wiki/Adansonia"),
    emblem("ZAF", "tree", "Real yellowwood", "Podocarpus latifolius", adopted="1975", wiki="https://en.wikipedia.org/wiki/Podocarpus_latifolius"),
    emblem("LKA", "tree", "Na tree", "Mesua ferrea", adopted="26 February 1986", wiki="https://en.wikipedia.org/wiki/Mesua_ferrea"),
    emblem("USA", "tree", "Oak", "Quercus", rank="genus", adopted="8 December 2004", source={"title": "36 U.S.C. section 305, national tree", "url": "https://uscode.house.gov/view.xhtml?req=granuleid:USC-prelim-title36-section305&num=0&edition=prelim", "kind": "Act of Congress"}, notes="The statute names the genus Quercus. It does not name a species.", wiki="https://en.wikipedia.org/wiki/Oak"),
    emblem("VUT", "tree", "Namele", "Cycas rumphii", adopted="30 July 1980", notes="Declared as Cycas rumphii. Kew's checklist does not treat that species as native to Vanuatu. The 2013 compilation notes that the Vanuatu plant may be Cycas seemannii, which the checklist does record as native there.", wiki="https://en.wikipedia.org/wiki/Cycas_rumphii"),
    emblem("VEN", "tree", "Araguaney", "Handroanthus chrysanthus", adopted="29 May 1948", notes="Declared as Tabebuia chrysantha. The 2013 compilation uses Handroanthus chrysanthus.", wiki="https://en.wikipedia.org/wiki/Handroanthus_chrysanthus"),
    emblem("YEM", "tree", "Dragon blood tree", "Dracaena cinnabari", adopted="2008", wiki="https://en.wikipedia.org/wiki/Dracaena_cinnabari"),
    emblem("PRY", "tree", "Lapacho", "Handroanthus", rank="genus", adopted="7 June 2012", source={"title": "Law No. 4631, Congress of Paraguay", "url": "https://www.bacn.gov.py/leyes-paraguayas/2712/ley-n-4631-declara-arbol-nacional-al-lapacho-tajy", "kind": "statute"}, notes="Law 4631 names every species of Tabebuia and Handroanthus commonly called lapacho or tajy."),
    emblem("PRY", "tree", "Lapacho", "Tabebuia", rank="genus", adopted="7 June 2012", source={"title": "Law No. 4631, Congress of Paraguay", "url": "https://www.bacn.gov.py/leyes-paraguayas/2712/ley-n-4631-declara-arbol-nacional-al-lapacho-tajy", "kind": "statute"}, notes="Law 4631 names every species of Tabebuia and Handroanthus commonly called lapacho or tajy."),
    emblem("PRY", "plant", "Mbokaja palm", "Acrocomia totai", adopted="6 December 2024", source={"title": "Law No. 7380, Congress of Paraguay", "url": "https://silpy.congreso.gov.py/web/ley/145093", "kind": "statute"}, notes="Law 7380 declares the mbokaja palm the national plant. Its flower is the national flower."),
    emblem("PRT", "tree", "Cork oak", "Quercus suber", adopted="22 December 2011", source={"title": "Assembly of the Republic Resolution No. 15/2012", "url": "https://diariodarepublica.pt/dr/detalhe/resolucao-assembleia-republica/15-2012-543062", "kind": "parliamentary resolution"}, notes="The resolution was approved on 22 December 2011 and published on 10 February 2012. The 2013 compilation still listed Portugal among countries that had reported no biological emblems.", wiki="https://en.wikipedia.org/wiki/Quercus_suber"),
]
