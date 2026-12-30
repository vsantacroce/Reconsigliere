# Carte des modules

_Page générée par `python outils/docs.py` à partir du code : ne pas la modifier à la main._

Une flèche A → B veut dire « A utilise B » : changer B peut changer le comportement de A.

```mermaid
flowchart LR
  m___main__["__main__"]
  m_affichage["affichage"]
  m_annee_choisie["annee_choisie"]
  m_apercu_pdf["apercu_pdf"]
  m_apprentissage["apprentissage"]
  m_assurances["assurances"]
  m_bandeau_verification["bandeau_verification"]
  m_cadenas["cadenas"]
  m_chaine["chaine"]
  m_changements["changements"]
  m_chargement["chargement"]
  m_config["config"]
  m_contrats["contrats"]
  m_controle_canton["controle_canton"]
  m_copies["copies"]
  m_corrections["corrections"]
  m_employes["employes"]
  m_exercices["exercices"]
  m_fenetre["fenetre"]
  m_impot_source["impot_source"]
  m_installation["installation"]
  m_ligne_chaine["ligne_chaine"]
  m_lpp["lpp"]
  m_navigation["navigation"]
  m_notes["notes"]
  m_nuage["nuage"]
  m_onglet_apprentissage["onglet_apprentissage"]
  m_onglet_assurances["onglet_assurances"]
  m_onglet_banques["onglet_banques"]
  m_onglet_bruts["onglet_bruts"]
  m_onglet_controle["onglet_controle"]
  m_onglet_documents["onglet_documents"]
  m_onglet_employes["onglet_employes"]
  m_onglet_etapes["onglet_etapes"]
  m_onglet_fiches["onglet_fiches"]
  m_onglet_impot_source["onglet_impot_source"]
  m_onglet_salaires["onglet_salaires"]
  m_onglets_societe["onglets_societe"]
  m_outils["outils"]
  m_pdf_extraction["pdf_extraction"]
  m_petit_detail["petit_detail"]
  m_pilote["pilote"]
  m_pilote_actions["pilote_actions"]
  m_place_fenetre["place_fenetre"]
  m_presence["presence"]
  m_rapprochement["rapprochement"]
  m_resultats["resultats"]
  m_saisie_assurance["saisie_assurance"]
  m_saisie_employe["saisie_employe"]
  m_societe["societe"]
  m_sorties["sorties"]
  m_tableaux["tableaux"]
  m_telecommande["telecommande"]
  m_verification["verification"]
  m_vue_chaine["vue_chaine"]
  m_vue_lpp["vue_lpp"]
  m_vue_notes["vue_notes"]
  subgraph banques
  m_banques__copie["copie"]
  m_banques__depot["depot"]
  m_banques__etiquettes["etiquettes"]
  m_banques__export["export"]
  m_banques__journal["journal"]
  m_banques__lecteurs["lecteurs"]
  m_banques__officiel["officiel"]
  m_banques__par_employe["par_employe"]
  m_banques__regles["regles"]
  m_banques__releve["releve"]
  m_banques__reprise["reprise"]
  m_banques__travail["travail"]
  end
  subgraph importation
  m_importation__banc["banc"]
  m_importation__catalogue["catalogue"]
  m_importation__classement["classement"]
  m_importation__continuite["continuite"]
  m_importation__extracteurs["extracteurs"]
  m_importation__ia["ia"]
  m_importation__pages["pages"]
  m_importation__pipeline["pipeline"]
  m_importation__sorties["sorties"]
  end
  subgraph salaires
  m_salaires__bruts["bruts"]
  m_salaires__calcul["calcul"]
  m_salaires__copie["copie"]
  m_salaires__etapes["etapes"]
  m_salaires__export_etapes["export_etapes"]
  m_salaires__fiche["fiche"]
  m_salaires__fiches_odoo["fiches_odoo"]
  m_salaires__lecture_etapes["lecture_etapes"]
  m_salaires__lecture_paie["lecture_paie"]
  m_salaires__lectures["lectures"]
  m_salaires__paiements["paiements"]
  m_salaires__paye["paye"]
  m_salaires__reconciliation["reconciliation"]
  end
  subgraph windows
  m_windows__demarrer["demarrer"]
  end
  m___main__ --> m_apprentissage
  m___main__ --> m_chargement
  m___main__ --> m_config
  m___main__ --> m_corrections
  m___main__ --> m_exercices
  m___main__ --> m_importation__banc
  m___main__ --> m_importation__ia
  m___main__ --> m_importation__pipeline
  m___main__ --> m_installation
  m___main__ --> m_pdf_extraction
  m___main__ --> m_rapprochement
  m___main__ --> m_resultats
  m___main__ --> m_sorties
  m___main__ --> m_verification
  m_annee_choisie --> m_affichage
  m_annee_choisie --> m_chaine
  m_annee_choisie --> m_installation
  m_apprentissage --> m_config
  m_apprentissage --> m_copies
  m_apprentissage --> m_exercices
  m_apprentissage --> m_nuage
  m_apprentissage --> m_outils
  m_apprentissage --> m_rapprochement
  m_assurances --> m_config
  m_assurances --> m_copies
  m_assurances --> m_lpp
  m_assurances --> m_nuage
  m_assurances --> m_verification
  m_bandeau_verification --> m_affichage
  m_bandeau_verification --> m_cadenas
  m_bandeau_verification --> m_chaine
  m_bandeau_verification --> m_copies
  m_bandeau_verification --> m_installation
  m_bandeau_verification --> m_onglet_etapes
  m_bandeau_verification --> m_tableaux
  m_bandeau_verification --> m_verification
  m_banques__copie --> m_banques__export
  m_banques__copie --> m_banques__lecteurs
  m_banques__copie --> m_banques__officiel
  m_banques__copie --> m_banques__travail
  m_banques__copie --> m_config
  m_banques__copie --> m_verification
  m_banques__depot --> m_banques__lecteurs
  m_banques__depot --> m_banques__officiel
  m_banques__depot --> m_banques__regles
  m_banques__depot --> m_banques__reprise
  m_banques__depot --> m_verification
  m_banques__etiquettes --> m_banques__releve
  m_banques__etiquettes --> m_banques__travail
  m_banques__etiquettes --> m_config
  m_banques__export --> m_banques__journal
  m_banques__export --> m_banques__travail
  m_banques__export --> m_config
  m_banques__export --> m_nuage
  m_banques__export --> m_salaires__fiche
  m_banques__export --> m_salaires__reconciliation
  m_banques__journal --> m_banques__officiel
  m_banques__journal --> m_nuage
  m_banques__journal --> m_verification
  m_banques__lecteurs --> m_config
  m_banques__lecteurs --> m_nuage
  m_banques__officiel --> m_banques__lecteurs
  m_banques__officiel --> m_banques__releve
  m_banques__officiel --> m_config
  m_banques__officiel --> m_nuage
  m_banques__officiel --> m_verification
  m_banques__par_employe --> m_banques__etiquettes
  m_banques__par_employe --> m_banques__travail
  m_banques__regles --> m_banques__journal
  m_banques__regles --> m_banques__lecteurs
  m_banques__regles --> m_banques__officiel
  m_banques__regles --> m_banques__travail
  m_banques__regles --> m_verification
  m_banques__releve --> m_banques__lecteurs
  m_banques__releve --> m_banques__officiel
  m_banques__releve --> m_verification
  m_banques__reprise --> m_banques__journal
  m_banques__reprise --> m_banques__lecteurs
  m_banques__reprise --> m_banques__officiel
  m_banques__reprise --> m_banques__travail
  m_banques__reprise --> m_verification
  m_banques__travail --> m_banques__journal
  m_banques__travail --> m_banques__lecteurs
  m_banques__travail --> m_banques__officiel
  m_banques__travail --> m_config
  m_banques__travail --> m_verification
  m_cadenas --> m_affichage
  m_chaine --> m_apprentissage
  m_chaine --> m_assurances
  m_chaine --> m_banques__copie
  m_chaine --> m_banques__etiquettes
  m_chaine --> m_banques__releve
  m_chaine --> m_config
  m_chaine --> m_contrats
  m_chaine --> m_controle_canton
  m_chaine --> m_copies
  m_chaine --> m_employes
  m_chaine --> m_exercices
  m_chaine --> m_importation__catalogue
  m_chaine --> m_impot_source
  m_chaine --> m_lpp
  m_chaine --> m_onglets_societe
  m_chaine --> m_resultats
  m_chaine --> m_salaires__bruts
  m_chaine --> m_salaires__copie
  m_chaine --> m_salaires__fiches_odoo
  m_chaine --> m_verification
  m_chargement --> m_config
  m_chargement --> m_outils
  m_controle_canton --> m_config
  m_controle_canton --> m_copies
  m_controle_canton --> m_impot_source
  m_copies --> m_config
  m_copies --> m_nuage
  m_corrections --> m_config
  m_corrections --> m_nuage
  m_corrections --> m_outils
  m_corrections --> m_verification
  m_employes --> m_config
  m_employes --> m_copies
  m_employes --> m_nuage
  m_employes --> m_verification
  m_exercices --> m_nuage
  m_exercices --> m_societe
  m_exercices --> m_verification
  m_fenetre --> m___main__
  m_fenetre --> m_affichage
  m_fenetre --> m_annee_choisie
  m_fenetre --> m_bandeau_verification
  m_fenetre --> m_chaine
  m_fenetre --> m_config
  m_fenetre --> m_exercices
  m_fenetre --> m_importation__classement
  m_fenetre --> m_importation__ia
  m_fenetre --> m_importation__pipeline
  m_fenetre --> m_installation
  m_fenetre --> m_ligne_chaine
  m_fenetre --> m_navigation
  m_fenetre --> m_nuage
  m_fenetre --> m_onglet_apprentissage
  m_fenetre --> m_onglet_banques
  m_fenetre --> m_onglet_controle
  m_fenetre --> m_onglet_documents
  m_fenetre --> m_onglet_employes
  m_fenetre --> m_onglet_salaires
  m_fenetre --> m_onglets_societe
  m_fenetre --> m_pilote
  m_fenetre --> m_place_fenetre
  m_fenetre --> m_presence
  m_fenetre --> m_resultats
  m_fenetre --> m_societe
  m_fenetre --> m_tableaux
  m_fenetre --> m_verification
  m_fenetre --> m_vue_chaine
  m_fenetre --> m_vue_notes
  m_importation__banc --> m_importation__ia
  m_importation__catalogue --> m_config
  m_importation__catalogue --> m_copies
  m_importation__catalogue --> m_importation__classement
  m_importation__catalogue --> m_importation__sorties
  m_importation__catalogue --> m_outils
  m_importation__catalogue --> m_verification
  m_importation__classement --> m_importation__pages
  m_importation__classement --> m_outils
  m_importation__continuite --> m_importation__classement
  m_importation__continuite --> m_importation__pages
  m_importation__continuite --> m_outils
  m_importation__extracteurs --> m_config
  m_importation__extracteurs --> m_importation__classement
  m_importation__extracteurs --> m_importation__continuite
  m_importation__extracteurs --> m_importation__pages
  m_importation__extracteurs --> m_outils
  m_importation__ia --> m_importation__classement
  m_importation__ia --> m_installation
  m_importation__ia --> m_outils
  m_importation__pages --> m_config
  m_importation__pages --> m_outils
  m_importation__pages --> m_pdf_extraction
  m_importation__pipeline --> m_config
  m_importation__pipeline --> m_importation__catalogue
  m_importation__pipeline --> m_importation__classement
  m_importation__pipeline --> m_importation__continuite
  m_importation__pipeline --> m_importation__extracteurs
  m_importation__pipeline --> m_importation__ia
  m_importation__pipeline --> m_importation__pages
  m_importation__pipeline --> m_importation__sorties
  m_importation__pipeline --> m_nuage
  m_importation__pipeline --> m_outils
  m_importation__pipeline --> m_verification
  m_importation__sorties --> m_importation__classement
  m_importation__sorties --> m_nuage
  m_importation__sorties --> m_outils
  m_impot_source --> m_config
  m_impot_source --> m_employes
  m_impot_source --> m_verification
  m_installation --> m_nuage
  m_ligne_chaine --> m_affichage
  m_ligne_chaine --> m_bandeau_verification
  m_ligne_chaine --> m_chaine
  m_ligne_chaine --> m_contrats
  m_ligne_chaine --> m_vue_chaine
  m_lpp --> m_assurances
  m_lpp --> m_config
  m_lpp --> m_employes
  m_lpp --> m_verification
  m_notes --> m_config
  m_notes --> m_contrats
  m_notes --> m_nuage
  m_onglet_apprentissage --> m_affichage
  m_onglet_apprentissage --> m_apprentissage
  m_onglet_apprentissage --> m_bandeau_verification
  m_onglet_apprentissage --> m_config
  m_onglet_apprentissage --> m_corrections
  m_onglet_apprentissage --> m_exercices
  m_onglet_apprentissage --> m_tableaux
  m_onglet_apprentissage --> m_verification
  m_onglet_assurances --> m_affichage
  m_onglet_assurances --> m_annee_choisie
  m_onglet_assurances --> m_apercu_pdf
  m_onglet_assurances --> m_assurances
  m_onglet_assurances --> m_bandeau_verification
  m_onglet_assurances --> m_chaine
  m_onglet_assurances --> m_installation
  m_onglet_assurances --> m_lpp
  m_onglet_assurances --> m_onglet_etapes
  m_onglet_assurances --> m_saisie_assurance
  m_onglet_assurances --> m_salaires__fiche
  m_onglet_assurances --> m_salaires__lectures
  m_onglet_assurances --> m_telecommande
  m_onglet_assurances --> m_verification
  m_onglet_assurances --> m_vue_lpp
  m_onglet_banques --> m_affichage
  m_onglet_banques --> m_annee_choisie
  m_onglet_banques --> m_bandeau_verification
  m_onglet_banques --> m_banques__copie
  m_onglet_banques --> m_banques__depot
  m_onglet_banques --> m_banques__etiquettes
  m_onglet_banques --> m_banques__journal
  m_onglet_banques --> m_banques__lecteurs
  m_onglet_banques --> m_banques__officiel
  m_onglet_banques --> m_banques__par_employe
  m_onglet_banques --> m_banques__releve
  m_onglet_banques --> m_banques__travail
  m_onglet_banques --> m_cadenas
  m_onglet_banques --> m_chaine
  m_onglet_banques --> m_config
  m_onglet_banques --> m_onglet_etapes
  m_onglet_banques --> m_salaires__fiche
  m_onglet_banques --> m_tableaux
  m_onglet_banques --> m_verification
  m_onglet_bruts --> m_affichage
  m_onglet_bruts --> m_bandeau_verification
  m_onglet_bruts --> m_cadenas
  m_onglet_bruts --> m_chaine
  m_onglet_bruts --> m_employes
  m_onglet_bruts --> m_onglet_etapes
  m_onglet_bruts --> m_salaires__bruts
  m_onglet_bruts --> m_salaires__copie
  m_onglet_bruts --> m_tableaux
  m_onglet_bruts --> m_verification
  m_onglet_controle --> m_affichage
  m_onglet_controle --> m_annee_choisie
  m_onglet_controle --> m_bandeau_verification
  m_onglet_controle --> m_chaine
  m_onglet_controle --> m_controle_canton
  m_onglet_controle --> m_employes
  m_onglet_controle --> m_impot_source
  m_onglet_controle --> m_onglet_etapes
  m_onglet_controle --> m_tableaux
  m_onglet_documents --> m_affichage
  m_onglet_documents --> m_annee_choisie
  m_onglet_documents --> m_bandeau_verification
  m_onglet_documents --> m_copies
  m_onglet_documents --> m_importation__catalogue
  m_onglet_documents --> m_importation__classement
  m_onglet_documents --> m_tableaux
  m_onglet_documents --> m_verification
  m_onglet_employes --> m_affichage
  m_onglet_employes --> m_apercu_pdf
  m_onglet_employes --> m_bandeau_verification
  m_onglet_employes --> m_cadenas
  m_onglet_employes --> m_chaine
  m_onglet_employes --> m_employes
  m_onglet_employes --> m_installation
  m_onglet_employes --> m_onglet_etapes
  m_onglet_employes --> m_saisie_employe
  m_onglet_employes --> m_tableaux
  m_onglet_employes --> m_verification
  m_onglet_etapes --> m_affichage
  m_onglet_etapes --> m_tableaux
  m_onglet_fiches --> m_affichage
  m_onglet_fiches --> m_apercu_pdf
  m_onglet_fiches --> m_config
  m_onglet_fiches --> m_onglet_etapes
  m_onglet_fiches --> m_petit_detail
  m_onglet_fiches --> m_salaires__fiches_odoo
  m_onglet_fiches --> m_salaires__lecture_paie
  m_onglet_fiches --> m_salaires__paye
  m_onglet_fiches --> m_tableaux
  m_onglet_impot_source --> m_affichage
  m_onglet_impot_source --> m_annee_choisie
  m_onglet_impot_source --> m_bandeau_verification
  m_onglet_impot_source --> m_cadenas
  m_onglet_impot_source --> m_chaine
  m_onglet_impot_source --> m_config
  m_onglet_impot_source --> m_impot_source
  m_onglet_impot_source --> m_onglet_etapes
  m_onglet_impot_source --> m_petit_detail
  m_onglet_impot_source --> m_tableaux
  m_onglet_impot_source --> m_verification
  m_onglet_salaires --> m_affichage
  m_onglet_salaires --> m_annee_choisie
  m_onglet_salaires --> m_bandeau_verification
  m_onglet_salaires --> m_chaine
  m_onglet_salaires --> m_config
  m_onglet_salaires --> m_contrats
  m_onglet_salaires --> m_copies
  m_onglet_salaires --> m_employes
  m_onglet_salaires --> m_installation
  m_onglet_salaires --> m_ligne_chaine
  m_onglet_salaires --> m_onglet_assurances
  m_onglet_salaires --> m_onglet_bruts
  m_onglet_salaires --> m_onglet_etapes
  m_onglet_salaires --> m_onglet_fiches
  m_onglet_salaires --> m_onglet_impot_source
  m_onglet_salaires --> m_salaires__bruts
  m_onglet_salaires --> m_salaires__copie
  m_onglet_salaires --> m_salaires__etapes
  m_onglet_salaires --> m_salaires__fiche
  m_onglet_salaires --> m_salaires__lectures
  m_onglet_salaires --> m_salaires__reconciliation
  m_onglet_salaires --> m_tableaux
  m_onglets_societe --> m_affichage
  m_onglets_societe --> m_annee_choisie
  m_onglets_societe --> m_bandeau_verification
  m_onglets_societe --> m_copies
  m_onglets_societe --> m_exercices
  m_onglets_societe --> m_societe
  m_onglets_societe --> m_tableaux
  m_onglets_societe --> m_verification
  m_pdf_extraction --> m_config
  m_pdf_extraction --> m_outils
  m_petit_detail --> m_affichage
  m_petit_detail --> m_onglet_etapes
  m_petit_detail --> m_tableaux
  m_pilote --> m_affichage
  m_pilote --> m_annee_choisie
  m_pilote --> m_assurances
  m_pilote --> m_bandeau_verification
  m_pilote --> m_banques__copie
  m_pilote --> m_banques__depot
  m_pilote --> m_banques__etiquettes
  m_pilote --> m_banques__officiel
  m_pilote --> m_banques__par_employe
  m_pilote --> m_banques__releve
  m_pilote --> m_banques__travail
  m_pilote --> m_changements
  m_pilote --> m_config
  m_pilote --> m_contrats
  m_pilote --> m_employes
  m_pilote --> m_exercices
  m_pilote --> m_impot_source
  m_pilote --> m_lpp
  m_pilote --> m_navigation
  m_pilote --> m_notes
  m_pilote --> m_onglet_banques
  m_pilote --> m_onglet_etapes
  m_pilote --> m_onglet_impot_source
  m_pilote --> m_pilote_actions
  m_pilote --> m_presence
  m_pilote --> m_tableaux
  m_pilote --> m_telecommande
  m_pilote --> m_verification
  m_pilote --> m_vue_chaine
  m_pilote --> m_vue_notes
  m_pilote_actions --> m_apprentissage
  m_pilote_actions --> m_assurances
  m_pilote_actions --> m_banques__copie
  m_pilote_actions --> m_banques__lecteurs
  m_pilote_actions --> m_banques__officiel
  m_pilote_actions --> m_config
  m_pilote_actions --> m_contrats
  m_pilote_actions --> m_corrections
  m_pilote_actions --> m_employes
  m_pilote_actions --> m_exercices
  m_pilote_actions --> m_importation__catalogue
  m_pilote_actions --> m_importation__classement
  m_pilote_actions --> m_installation
  m_pilote_actions --> m_salaires__fiche
  m_pilote_actions --> m_salaires__lecture_paie
  m_pilote_actions --> m_salaires__lectures
  m_pilote_actions --> m_salaires__reconciliation
  m_pilote_actions --> m_societe
  m_pilote_actions --> m_telecommande
  m_place_fenetre --> m_installation
  m_rapprochement --> m_config
  m_rapprochement --> m_outils
  m_resultats --> m_config
  m_resultats --> m_copies
  m_resultats --> m_nuage
  m_saisie_assurance --> m_assurances
  m_saisie_assurance --> m_changements
  m_saisie_employe --> m_changements
  m_saisie_employe --> m_employes
  m_saisie_employe --> m_telecommande
  m_salaires__bruts --> m_config
  m_salaires__bruts --> m_copies
  m_salaires__bruts --> m_employes
  m_salaires__bruts --> m_verification
  m_salaires__calcul --> m_assurances
  m_salaires__calcul --> m_config
  m_salaires__calcul --> m_employes
  m_salaires__calcul --> m_impot_source
  m_salaires__calcul --> m_salaires__bruts
  m_salaires__calcul --> m_salaires__lecture_etapes
  m_salaires__copie --> m_copies
  m_salaires__copie --> m_salaires__bruts
  m_salaires__copie --> m_salaires__etapes
  m_salaires__copie --> m_salaires__paye
  m_salaires__copie --> m_salaires__reconciliation
  m_salaires__copie --> m_verification
  m_salaires__etapes --> m_config
  m_salaires__etapes --> m_salaires__calcul
  m_salaires__etapes --> m_salaires__fiches_odoo
  m_salaires__etapes --> m_salaires__lecture_etapes
  m_salaires__etapes --> m_salaires__lecture_paie
  m_salaires__etapes --> m_salaires__paiements
  m_salaires__etapes --> m_salaires__paye
  m_salaires__etapes --> m_salaires__reconciliation
  m_salaires__export_etapes --> m_config
  m_salaires__export_etapes --> m_copies
  m_salaires__export_etapes --> m_nuage
  m_salaires__export_etapes --> m_salaires__bruts
  m_salaires__export_etapes --> m_salaires__etapes
  m_salaires__export_etapes --> m_salaires__fiche
  m_salaires__export_etapes --> m_salaires__paye
  m_salaires__export_etapes --> m_salaires__reconciliation
  m_salaires__fiche --> m_config
  m_salaires__fiche --> m_nuage
  m_salaires__fiches_odoo --> m_config
  m_salaires__fiches_odoo --> m_employes
  m_salaires__fiches_odoo --> m_nuage
  m_salaires__fiches_odoo --> m_salaires__calcul
  m_salaires__fiches_odoo --> m_salaires__lecture_paie
  m_salaires__lecture_etapes --> m_config
  m_salaires__lecture_etapes --> m_salaires__lecture_paie
  m_salaires__lecture_paie --> m_config
  m_salaires__lecture_paie --> m_salaires__fiche
  m_salaires__lectures --> m_config
  m_salaires__lectures --> m_nuage
  m_salaires__lectures --> m_salaires__lecture_paie
  m_salaires__paiements --> m_banques__copie
  m_salaires__paiements --> m_banques__etiquettes
  m_salaires__paiements --> m_banques__lecteurs
  m_salaires__paiements --> m_banques__par_employe
  m_salaires__paiements --> m_config
  m_salaires__paiements --> m_employes
  m_salaires__paiements --> m_salaires__fiche
  m_salaires__paiements --> m_salaires__fiches_odoo
  m_salaires__paye --> m_banques__etiquettes
  m_salaires__paye --> m_config
  m_salaires__paye --> m_salaires__fiches_odoo
  m_salaires__paye --> m_salaires__lecture_paie
  m_salaires__reconciliation --> m_config
  m_salaires__reconciliation --> m_nuage
  m_salaires__reconciliation --> m_salaires__fiche
  m_societe --> m_config
  m_societe --> m_installation
  m_societe --> m_nuage
  m_sorties --> m_config
  m_sorties --> m_nuage
  m_sorties --> m_outils
  m_sorties --> m_rapprochement
  m_tableaux --> m_affichage
  m_tableaux --> m_installation
  m_telecommande --> m_config
  m_telecommande --> m_contrats
  m_telecommande --> m_nuage
  m_verification --> m_config
  m_verification --> m_nuage
  m_verification --> m_presence
  m_vue_chaine --> m_affichage
  m_vue_chaine --> m_annee_choisie
  m_vue_chaine --> m_bandeau_verification
  m_vue_chaine --> m_chaine
  m_vue_chaine --> m_config
  m_vue_chaine --> m_contrats
  m_vue_lpp --> m_affichage
  m_vue_lpp --> m_assurances
  m_vue_lpp --> m_bandeau_verification
  m_vue_lpp --> m_cadenas
  m_vue_lpp --> m_chaine
  m_vue_lpp --> m_lpp
  m_vue_lpp --> m_saisie_assurance
  m_vue_lpp --> m_tableaux
  m_vue_lpp --> m_verification
  m_vue_notes --> m_affichage
  m_vue_notes --> m_annee_choisie
  m_vue_notes --> m_chaine
  m_vue_notes --> m_contrats
  m_vue_notes --> m_employes
  m_vue_notes --> m_notes
  m_vue_notes --> m_vue_chaine
```

| Module | Fichier | Lignes | Utilisé par |
|---|---|---|---|
| [__main__](modules/__main__.md) | `src/reconsigliere/__main__.py` | 156 | fenetre |
| [affichage](modules/affichage.md) | `src/reconsigliere/affichage.py` | 71 | annee_choisie, bandeau_verification, cadenas, fenetre, ligne_chaine, onglet_apprentissage, onglet_assurances, onglet_banques, onglet_bruts, onglet_controle, onglet_documents, onglet_employes, onglet_etapes, onglet_fiches, onglet_impot_source, onglet_salaires, onglets_societe, petit_detail, pilote, tableaux, vue_chaine, vue_lpp, vue_notes |
| [annee_choisie](modules/annee_choisie.md) | `src/reconsigliere/annee_choisie.py` | 157 | fenetre, onglet_assurances, onglet_banques, onglet_controle, onglet_documents, onglet_impot_source, onglet_salaires, onglets_societe, pilote, vue_chaine, vue_notes |
| [apercu_pdf](modules/apercu_pdf.md) | `src/reconsigliere/apercu_pdf.py` | 133 | onglet_assurances, onglet_employes, onglet_fiches |
| [apprentissage](modules/apprentissage.md) | `src/reconsigliere/apprentissage.py` | 491 | __main__, chaine, onglet_apprentissage, pilote_actions |
| [assurances](modules/assurances.md) | `src/reconsigliere/assurances.py` | 325 | chaine, lpp, onglet_assurances, pilote, pilote_actions, saisie_assurance, salaires.calcul, vue_lpp |
| [bandeau_verification](modules/bandeau_verification.md) | `src/reconsigliere/bandeau_verification.py` | 357 | fenetre, ligne_chaine, onglet_apprentissage, onglet_assurances, onglet_banques, onglet_bruts, onglet_controle, onglet_documents, onglet_employes, onglet_impot_source, onglet_salaires, onglets_societe, pilote, vue_chaine, vue_lpp |
| [banques.copie](modules/banques/copie.md) | `src/reconsigliere/banques/copie.py` | 88 | chaine, onglet_banques, pilote, pilote_actions, salaires.paiements |
| [banques.depot](modules/banques/depot.md) | `src/reconsigliere/banques/depot.py` | 100 | onglet_banques, pilote |
| [banques.etiquettes](modules/banques/etiquettes.md) | `src/reconsigliere/banques/etiquettes.py` | 129 | banques.par_employe, chaine, onglet_banques, pilote, salaires.paiements, salaires.paye |
| [banques.export](modules/banques/export.md) | `src/reconsigliere/banques/export.py` | 103 | banques.copie |
| [banques.journal](modules/banques/journal.md) | `src/reconsigliere/banques/journal.py` | 53 | banques.export, banques.regles, banques.reprise, banques.travail, onglet_banques |
| [banques.lecteurs](modules/banques/lecteurs.md) | `src/reconsigliere/banques/lecteurs.py` | 366 | banques.copie, banques.depot, banques.officiel, banques.regles, banques.releve, banques.reprise, banques.travail, onglet_banques, pilote_actions, salaires.paiements |
| [banques.officiel](modules/banques/officiel.md) | `src/reconsigliere/banques/officiel.py` | 355 | banques.copie, banques.depot, banques.journal, banques.regles, banques.releve, banques.reprise, banques.travail, onglet_banques, pilote, pilote_actions |
| [banques.par_employe](modules/banques/par_employe.md) | `src/reconsigliere/banques/par_employe.py` | 85 | onglet_banques, pilote, salaires.paiements |
| [banques.regles](modules/banques/regles.md) | `src/reconsigliere/banques/regles.py` | 57 | banques.depot |
| [banques.releve](modules/banques/releve.md) | `src/reconsigliere/banques/releve.py` | 172 | banques.etiquettes, banques.officiel, chaine, onglet_banques, pilote |
| [banques.reprise](modules/banques/reprise.md) | `src/reconsigliere/banques/reprise.py` | 147 | banques.depot |
| [banques.travail](modules/banques/travail.md) | `src/reconsigliere/banques/travail.py` | 211 | banques.copie, banques.etiquettes, banques.export, banques.par_employe, banques.regles, banques.reprise, onglet_banques, pilote |
| [cadenas](modules/cadenas.md) | `src/reconsigliere/cadenas.py` | 59 | bandeau_verification, onglet_banques, onglet_bruts, onglet_employes, onglet_impot_source, vue_lpp |
| [chaine](modules/chaine.md) | `src/reconsigliere/chaine.py` | 558 | annee_choisie, bandeau_verification, fenetre, ligne_chaine, onglet_assurances, onglet_banques, onglet_bruts, onglet_controle, onglet_employes, onglet_impot_source, onglet_salaires, vue_chaine, vue_lpp, vue_notes |
| [changements](modules/changements.md) | `src/reconsigliere/changements.py` | 25 | pilote, saisie_assurance, saisie_employe |
| [chargement](modules/chargement.md) | `src/reconsigliere/chargement.py` | 146 | __main__ |
| [config](modules/config.md) | `src/reconsigliere/config.py` | 104 | __main__, apprentissage, assurances, banques.copie, banques.etiquettes, banques.export, banques.lecteurs, banques.officiel, banques.travail, chaine, chargement, controle_canton, copies, corrections, employes, fenetre, importation.catalogue, importation.extracteurs, importation.pages, importation.pipeline, impot_source, lpp, notes, onglet_apprentissage, onglet_banques, onglet_fiches, onglet_impot_source, onglet_salaires, pdf_extraction, pilote, pilote_actions, rapprochement, resultats, salaires.bruts, salaires.calcul, salaires.etapes, salaires.export_etapes, salaires.fiche, salaires.fiches_odoo, salaires.lecture_etapes, salaires.lecture_paie, salaires.lectures, salaires.paiements, salaires.paye, salaires.reconciliation, societe, sorties, telecommande, verification, vue_chaine |
| [contrats](modules/contrats.md) | `src/reconsigliere/contrats.py` | 276 | chaine, ligne_chaine, notes, onglet_salaires, pilote, pilote_actions, telecommande, vue_chaine, vue_notes |
| [controle_canton](modules/controle_canton.md) | `src/reconsigliere/controle_canton.py` | 83 | chaine, onglet_controle |
| [copies](modules/copies.md) | `src/reconsigliere/copies.py` | 110 | apprentissage, assurances, bandeau_verification, chaine, controle_canton, employes, importation.catalogue, onglet_documents, onglet_salaires, onglets_societe, resultats, salaires.bruts, salaires.copie, salaires.export_etapes |
| [corrections](modules/corrections.md) | `src/reconsigliere/corrections.py` | 107 | __main__, onglet_apprentissage, pilote_actions |
| [employes](modules/employes.md) | `src/reconsigliere/employes.py` | 548 | chaine, impot_source, lpp, onglet_bruts, onglet_controle, onglet_employes, onglet_salaires, pilote, pilote_actions, saisie_employe, salaires.bruts, salaires.calcul, salaires.fiches_odoo, salaires.paiements, vue_notes |
| [exercices](modules/exercices.md) | `src/reconsigliere/exercices.py` | 710 | __main__, apprentissage, chaine, fenetre, onglet_apprentissage, onglets_societe, pilote, pilote_actions |
| [fenetre](modules/fenetre.md) | `src/reconsigliere/fenetre.py` | 1418 | — |
| [importation.banc](modules/importation/banc.md) | `src/reconsigliere/importation/banc.py` | 67 | __main__ |
| [importation.catalogue](modules/importation/catalogue.md) | `src/reconsigliere/importation/catalogue.py` | 284 | chaine, importation.pipeline, onglet_documents, pilote_actions |
| [importation.classement](modules/importation/classement.md) | `src/reconsigliere/importation/classement.py` | 107 | fenetre, importation.catalogue, importation.continuite, importation.extracteurs, importation.ia, importation.pipeline, importation.sorties, onglet_documents, pilote_actions |
| [importation.continuite](modules/importation/continuite.md) | `src/reconsigliere/importation/continuite.py` | 93 | importation.extracteurs, importation.pipeline |
| [importation.extracteurs](modules/importation/extracteurs.md) | `src/reconsigliere/importation/extracteurs.py` | 303 | importation.pipeline |
| [importation.ia](modules/importation/ia.md) | `src/reconsigliere/importation/ia.py` | 108 | __main__, fenetre, importation.banc, importation.pipeline |
| [importation.pages](modules/importation/pages.md) | `src/reconsigliere/importation/pages.py` | 148 | importation.classement, importation.continuite, importation.extracteurs, importation.pipeline |
| [importation.pipeline](modules/importation/pipeline.md) | `src/reconsigliere/importation/pipeline.py` | 188 | __main__, fenetre |
| [importation.sorties](modules/importation/sorties.md) | `src/reconsigliere/importation/sorties.py` | 126 | importation.catalogue, importation.pipeline |
| [impot_source](modules/impot_source.md) | `src/reconsigliere/impot_source.py` | 400 | chaine, controle_canton, onglet_controle, onglet_impot_source, pilote, salaires.calcul |
| [installation](modules/installation.md) | `src/reconsigliere/installation.py` | 203 | __main__, annee_choisie, bandeau_verification, fenetre, importation.ia, onglet_assurances, onglet_employes, onglet_salaires, pilote_actions, place_fenetre, societe, tableaux |
| [ligne_chaine](modules/ligne_chaine.md) | `src/reconsigliere/ligne_chaine.py` | 140 | fenetre, onglet_salaires |
| [lpp](modules/lpp.md) | `src/reconsigliere/lpp.py` | 181 | assurances, chaine, onglet_assurances, pilote, vue_lpp |
| [navigation](modules/navigation.md) | `src/reconsigliere/navigation.py` | 99 | fenetre, pilote |
| [notes](modules/notes.md) | `src/reconsigliere/notes.py` | 129 | pilote, vue_notes |
| [nuage](modules/nuage.md) | `src/reconsigliere/nuage.py` | 165 | apprentissage, assurances, banques.export, banques.journal, banques.lecteurs, banques.officiel, copies, corrections, employes, exercices, fenetre, importation.pipeline, importation.sorties, installation, notes, resultats, salaires.export_etapes, salaires.fiche, salaires.fiches_odoo, salaires.lectures, salaires.reconciliation, societe, sorties, telecommande, verification |
| [onglet_apprentissage](modules/onglet_apprentissage.md) | `src/reconsigliere/onglet_apprentissage.py` | 232 | fenetre |
| [onglet_assurances](modules/onglet_assurances.md) | `src/reconsigliere/onglet_assurances.py` | 509 | onglet_salaires |
| [onglet_banques](modules/onglet_banques.md) | `src/reconsigliere/onglet_banques.py` | 1032 | fenetre, pilote |
| [onglet_bruts](modules/onglet_bruts.md) | `src/reconsigliere/onglet_bruts.py` | 173 | onglet_salaires |
| [onglet_controle](modules/onglet_controle.md) | `src/reconsigliere/onglet_controle.py` | 173 | fenetre |
| [onglet_documents](modules/onglet_documents.md) | `src/reconsigliere/onglet_documents.py` | 305 | fenetre |
| [onglet_employes](modules/onglet_employes.md) | `src/reconsigliere/onglet_employes.py` | 744 | fenetre |
| [onglet_etapes](modules/onglet_etapes.md) | `src/reconsigliere/onglet_etapes.py` | 147 | bandeau_verification, onglet_assurances, onglet_banques, onglet_bruts, onglet_controle, onglet_employes, onglet_fiches, onglet_impot_source, onglet_salaires, petit_detail, pilote |
| [onglet_fiches](modules/onglet_fiches.md) | `src/reconsigliere/onglet_fiches.py` | 351 | onglet_salaires |
| [onglet_impot_source](modules/onglet_impot_source.md) | `src/reconsigliere/onglet_impot_source.py` | 437 | onglet_salaires, pilote |
| [onglet_salaires](modules/onglet_salaires.md) | `src/reconsigliere/onglet_salaires.py` | 527 | fenetre |
| [onglets_societe](modules/onglets_societe.md) | `src/reconsigliere/onglets_societe.py` | 266 | chaine, fenetre |
| [outils](modules/outils.md) | `src/reconsigliere/outils.py` | 79 | apprentissage, chargement, corrections, importation.catalogue, importation.classement, importation.continuite, importation.extracteurs, importation.ia, importation.pages, importation.pipeline, importation.sorties, pdf_extraction, rapprochement, sorties |
| [pdf_extraction](modules/pdf_extraction.md) | `src/reconsigliere/pdf_extraction.py` | 104 | __main__, importation.pages |
| [petit_detail](modules/petit_detail.md) | `src/reconsigliere/petit_detail.py` | 89 | onglet_fiches, onglet_impot_source |
| [pilote](modules/pilote.md) | `src/reconsigliere/pilote.py` | 894 | fenetre |
| [pilote_actions](modules/pilote_actions.md) | `src/reconsigliere/pilote_actions.py` | 352 | pilote |
| [place_fenetre](modules/place_fenetre.md) | `src/reconsigliere/place_fenetre.py` | 88 | fenetre |
| [presence](modules/presence.md) | `src/reconsigliere/presence.py` | 59 | fenetre, pilote, verification |
| [rapprochement](modules/rapprochement.md) | `src/reconsigliere/rapprochement.py` | 159 | __main__, apprentissage, sorties |
| [resultats](modules/resultats.md) | `src/reconsigliere/resultats.py` | 54 | __main__, chaine, fenetre |
| [saisie_assurance](modules/saisie_assurance.md) | `src/reconsigliere/saisie_assurance.py` | 114 | onglet_assurances, vue_lpp |
| [saisie_employe](modules/saisie_employe.md) | `src/reconsigliere/saisie_employe.py` | 152 | onglet_employes |
| [salaires.bruts](modules/salaires/bruts.md) | `src/reconsigliere/salaires/bruts.py` | 70 | chaine, onglet_bruts, onglet_salaires, salaires.calcul, salaires.copie, salaires.export_etapes |
| [salaires.calcul](modules/salaires/calcul.md) | `src/reconsigliere/salaires/calcul.py` | 254 | salaires.etapes, salaires.fiches_odoo |
| [salaires.copie](modules/salaires/copie.md) | `src/reconsigliere/salaires/copie.py` | 144 | chaine, onglet_bruts, onglet_salaires |
| [salaires.etapes](modules/salaires/etapes.md) | `src/reconsigliere/salaires/etapes.py` | 331 | onglet_salaires, salaires.copie, salaires.export_etapes |
| [salaires.export_etapes](modules/salaires/export_etapes.md) | `src/reconsigliere/salaires/export_etapes.py` | 215 | — |
| [salaires.fiche](modules/salaires/fiche.md) | `src/reconsigliere/salaires/fiche.py` | 213 | banques.export, onglet_assurances, onglet_banques, onglet_salaires, pilote_actions, salaires.export_etapes, salaires.lecture_paie, salaires.paiements, salaires.reconciliation |
| [salaires.fiches_odoo](modules/salaires/fiches_odoo.md) | `src/reconsigliere/salaires/fiches_odoo.py` | 378 | chaine, onglet_fiches, salaires.etapes, salaires.paiements, salaires.paye |
| [salaires.lecture_etapes](modules/salaires/lecture_etapes.md) | `src/reconsigliere/salaires/lecture_etapes.py` | 162 | salaires.calcul, salaires.etapes |
| [salaires.lecture_paie](modules/salaires/lecture_paie.md) | `src/reconsigliere/salaires/lecture_paie.py` | 333 | onglet_fiches, pilote_actions, salaires.etapes, salaires.fiches_odoo, salaires.lecture_etapes, salaires.lectures, salaires.paye |
| [salaires.lectures](modules/salaires/lectures.md) | `src/reconsigliere/salaires/lectures.py` | 99 | onglet_assurances, onglet_salaires, pilote_actions |
| [salaires.paiements](modules/salaires/paiements.md) | `src/reconsigliere/salaires/paiements.py` | 196 | salaires.etapes |
| [salaires.paye](modules/salaires/paye.md) | `src/reconsigliere/salaires/paye.py` | 346 | onglet_fiches, salaires.copie, salaires.etapes, salaires.export_etapes |
| [salaires.reconciliation](modules/salaires/reconciliation.md) | `src/reconsigliere/salaires/reconciliation.py` | 420 | banques.export, onglet_salaires, pilote_actions, salaires.copie, salaires.etapes, salaires.export_etapes |
| [societe](modules/societe.md) | `src/reconsigliere/societe.py` | 648 | exercices, fenetre, onglets_societe, pilote_actions |
| [sorties](modules/sorties.md) | `src/reconsigliere/sorties.py` | 102 | __main__ |
| [tableaux](modules/tableaux.md) | `src/reconsigliere/tableaux.py` | 500 | bandeau_verification, fenetre, onglet_apprentissage, onglet_banques, onglet_bruts, onglet_controle, onglet_documents, onglet_employes, onglet_etapes, onglet_fiches, onglet_impot_source, onglet_salaires, onglets_societe, petit_detail, pilote, vue_lpp |
| [telecommande](modules/telecommande.md) | `src/reconsigliere/telecommande.py` | 214 | onglet_assurances, pilote, pilote_actions, saisie_employe |
| [verification](modules/verification.md) | `src/reconsigliere/verification.py` | 173 | __main__, assurances, bandeau_verification, banques.copie, banques.depot, banques.journal, banques.officiel, banques.regles, banques.releve, banques.reprise, banques.travail, chaine, corrections, employes, exercices, fenetre, importation.catalogue, importation.pipeline, impot_source, lpp, onglet_apprentissage, onglet_assurances, onglet_banques, onglet_bruts, onglet_documents, onglet_employes, onglet_impot_source, onglets_societe, pilote, salaires.bruts, salaires.copie, vue_lpp |
| [vue_chaine](modules/vue_chaine.md) | `src/reconsigliere/vue_chaine.py` | 321 | fenetre, ligne_chaine, pilote, vue_notes |
| [vue_lpp](modules/vue_lpp.md) | `src/reconsigliere/vue_lpp.py` | 239 | onglet_assurances |
| [vue_notes](modules/vue_notes.md) | `src/reconsigliere/vue_notes.py` | 301 | fenetre, pilote |
| [windows.demarrer](modules/windows/demarrer.md) | `windows/demarrer.pyw` | 318 | — |
