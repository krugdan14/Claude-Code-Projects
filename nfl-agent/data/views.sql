-- Curated views that encode football definitions so the agent does not have to.
-- {s} is replaced with the catalog.schema. Statements are separated by double semicolons.

CREATE OR REPLACE VIEW {s}.team_records
COMMENT 'Wins, losses, ties and points per team per season, regular season (REG) or playoffs (POST).'
AS
WITH sides AS (
  SELECT season, CASE WHEN game_type = 'REG' THEN 'REG' ELSE 'POST' END AS season_type,
         home_team AS team, home_score AS pf, away_score AS pa
  FROM {s}.games WHERE home_score IS NOT NULL
  UNION ALL
  SELECT season, CASE WHEN game_type = 'REG' THEN 'REG' ELSE 'POST' END,
         away_team, away_score, home_score
  FROM {s}.games WHERE away_score IS NOT NULL
)
SELECT season, season_type, team,
       COUNT(*) AS games,
       SUM(CASE WHEN pf > pa THEN 1 ELSE 0 END) AS wins,
       SUM(CASE WHEN pf < pa THEN 1 ELSE 0 END) AS losses,
       SUM(CASE WHEN pf = pa THEN 1 ELSE 0 END) AS ties,
       SUM(pf) AS points_for, SUM(pa) AS points_against, SUM(pf) - SUM(pa) AS point_diff
FROM sides
GROUP BY season, season_type, team
;;
CREATE OR REPLACE VIEW {s}.qb_starts
COMMENT 'One row per starting quarterback per game played, 1999-present, with the result from that QB''s side.'
AS
WITH sides AS (
  SELECT game_id, season, week, game_type, gameday, home_team AS team, away_team AS opponent,
         TRUE AS is_home, home_qb_id AS qb_id, home_qb_name AS qb_name,
         home_score AS team_score, away_score AS opponent_score, overtime
  FROM {s}.games WHERE home_score IS NOT NULL
  UNION ALL
  SELECT game_id, season, week, game_type, gameday, away_team, home_team,
         FALSE, away_qb_id, away_qb_name, away_score, home_score, overtime
  FROM {s}.games WHERE home_score IS NOT NULL
)
SELECT game_id, season, week,
       CASE WHEN game_type = 'REG' THEN 'REG' ELSE 'POST' END AS season_type,
       game_type, gameday, team, opponent, is_home, qb_id, qb_name, team_score, opponent_score,
       CASE WHEN team_score > opponent_score THEN 'W'
            WHEN team_score < opponent_score THEN 'L' ELSE 'T' END AS result,
       team_score - opponent_score AS margin, overtime
FROM sides
;;
CREATE OR REPLACE VIEW {s}.player_seasons
COMMENT 'Regular-season stats per player per season (1999-present) with draft info and age. Exactly one row per player per season.'
AS
SELECT s.* EXCEPT (_rescued_data, recent_team),
       s.recent_team AS team,
       p.draft_year, p.draft_round, p.draft_pick, p.draft_team,
       p.draft_year IS NULL AS undrafted,
       p.rookie_season, p.college_name, p.birth_date,
       FLOOR(DATEDIFF(MAKE_DATE(s.season, 9, 1), TO_DATE(p.birth_date)) / 365.25) AS age_at_season_start
FROM {s}.player_season_stats s
LEFT JOIN {s}.players p ON s.player_id = p.gsis_id
WHERE s.player_id IS NOT NULL  -- source has one unnamed placeholder row per season
;;
CREATE OR REPLACE VIEW {s}.plays
COMMENT 'Simplified play-by-play (2016-present) with ready-made flags. Excludes kneels, spikes and plays wiped out by penalties.'
AS
SELECT
  pbp.game_id, pbp.play_id, pbp.season, pbp.week, pbp.season_type, pbp.game_date,
  pbp.posteam AS offense, pbp.defteam AS defense, pbp.home_team, pbp.away_team,
  pbp.qtr, pbp.down, pbp.ydstogo, pbp.yardline_100, pbp.game_seconds_remaining,
  pbp.half_seconds_remaining, pbp.score_differential, pbp.play_type, pbp.yards_gained,
  pbp.epa, pbp.wpa, CAST(pbp.success AS INT) = 1 AS success,
  -- who
  qb.display_name AS qb_name,  pbp_qb_id AS qb_id,
  rb.display_name AS rusher_name, pbp.rusher_player_id AS rusher_id,
  wr.display_name AS receiver_name, pbp.receiver_player_id AS receiver_id,
  kk.display_name AS kicker_name, pbp.kicker_player_id AS kicker_id,
  -- play classification
  pbp.qb_dropback = 1 AS is_dropback,
  pbp.pass_attempt = 1 AND pbp.sack = 0 AS is_pass_attempt,
  pbp.play_type = 'run' AND pbp.qb_scramble = 0 AS is_designed_run,
  pbp.qb_scramble = 1 AS is_scramble,
  pbp.sack = 1 AS is_sack,
  pbp.complete_pass = 1 AS is_completion,
  pbp.interception = 1 AS is_interception,
  pbp.fumble_lost = 1 AS is_fumble_lost,
  pbp.interception = 1 OR pbp.fumble_lost = 1 AS is_turnover,
  pbp.touchdown = 1 AND pbp.td_team = pbp.posteam AS is_offensive_td,
  pbp.first_down = 1 AS is_first_down,
  pbp.air_yards, pbp.yards_after_catch, pbp.cpoe,
  -- situations
  pbp.yardline_100 <= 20 AS in_red_zone,
  pbp.yardline_100 <= 10 AS inside_10,
  pbp.goal_to_go = 1 AS goal_to_go,
  pbp.down = 3 AS is_third_down,
  pbp.down = 3 AND pbp.third_down_converted = 1 AS third_down_converted,
  pbp.down = 4 AND pbp.play_type IN ('pass', 'run') AS went_for_it,
  pbp.down = 4 AND pbp.play_type IN ('pass', 'run') AND pbp.fourth_down_converted = 1 AS fourth_down_converted,
  pbp.field_goal_attempt = 1 AS is_field_goal_attempt, pbp.field_goal_result, pbp.kick_distance,
  pbp.punt_attempt = 1 AS is_punt,
  pbp.two_point_attempt = 1 AS is_two_point_attempt,
  pbp.qtr = 4 AND ABS(pbp.score_differential) <= 8 AS is_one_score_4th_qtr,
  pbp.wp BETWEEN 0.1 AND 0.9 AS is_competitive,  -- win prob 10-90%: excludes garbage time
  pbp.shotgun = 1 AS shotgun, pbp.no_huddle = 1 AS no_huddle,
  pbp.pass_length, pbp.pass_location, pbp.run_location,
  pbp.penalty = 1 AS had_penalty,
  pbp.drive, pbp.fixed_drive_result AS drive_result,
  pbp.`desc` AS description
FROM (
  SELECT *,
         CASE WHEN qb_dropback = 1 THEN COALESCE(passer_player_id, rusher_player_id) END AS pbp_qb_id
  FROM {s}.play_by_play
  WHERE play_type IN ('pass', 'run', 'punt', 'field_goal', 'extra_point', 'kickoff')
    AND COALESCE(qb_kneel, 0) = 0 AND COALESCE(qb_spike, 0) = 0
) pbp
LEFT JOIN {s}.players qb ON pbp.pbp_qb_id = qb.gsis_id
LEFT JOIN {s}.players rb ON pbp.rusher_player_id = rb.gsis_id
LEFT JOIN {s}.players wr ON pbp.receiver_player_id = wr.gsis_id
LEFT JOIN {s}.players kk ON pbp.kicker_player_id = kk.gsis_id
