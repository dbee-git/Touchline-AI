CREATE VIEW rates AS SELECT *, goals-pens AS npg,
  90.0*(goals-pens)/NULLIF(minutes,0) AS npg90,
  90.0*assists/NULLIF(minutes,0) AS a90,
  90.0*(goals+assists)/NULLIF(minutes,0) AS ga90,
  100.0*goals/NULLIF(shots,0) AS conversion FROM player;

-- Fraction of eligible peers strictly below the player's rate. Tied zeros receive zero.
CREATE TABLE ratings AS
WITH peers AS (
 SELECT edition,id,
 PERCENT_RANK() OVER(PARTITION BY edition ORDER BY npg90) AS scoring,
 PERCENT_RANK() OVER(PARTITION BY edition ORDER BY a90) AS supply,
 COUNT(*) OVER(PARTITION BY edition) AS population
 FROM rates WHERE minutes>=cutoff AND assists IS NOT NULL
), weighted AS (
 SELECT *,round(60*scoring+40*supply,1) AS score FROM peers
)
SELECT *,rank() OVER(PARTITION BY edition ORDER BY score DESC) AS place FROM weighted;
CREATE UNIQUE INDEX rated_player ON ratings(edition,id);
CREATE INDEX player_lookup ON player(edition,name);
