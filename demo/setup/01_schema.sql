-- Day 0 · schema and volume for the retention demo.
-- {{TARGET}} is replaced by the runner (default: _lab_treinamento.retencao).
CREATE SCHEMA IF NOT EXISTS {{TARGET}}
  COMMENT 'Funcef advanced training: synthetic participant data for the retention agent demo. All people, numbers and rules are synthetic.';

CREATE VOLUME IF NOT EXISTS {{TARGET}}.arquivos
  COMMENT 'Regulation document, scripted sessions and demo artefacts.';
