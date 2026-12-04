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
SELECT s.* EXCEPT (recent_team),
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
;;
CREATE OR REPLACE VIEW {s}.game_odds
COMMENT 'Betting lines per game with the favorite, spread from each side, win probabilities with the bookmaker margin removed, and implied team scores. Lines are a snapshot from the last data refresh.'
AS
WITH base AS (
  SELECT g.*,
    CASE WHEN home_moneyline < 0 THEN -home_moneyline / (-home_moneyline + 100.0)
         ELSE 100.0 / (home_moneyline + 100.0) END AS home_raw,
    CASE WHEN away_moneyline < 0 THEN -away_moneyline / (-away_moneyline + 100.0)
         ELSE 100.0 / (away_moneyline + 100.0) END AS away_raw
  FROM {s}.games g
  WHERE spread_line IS NOT NULL OR home_moneyline IS NOT NULL
)
SELECT game_id, season, week, game_type, gameday, gametime, home_team, away_team,
       home_score IS NOT NULL AS is_played, home_score, away_score,
       -- nflverse convention: spread_line > 0 means the HOME team is favored by that many points
       CASE WHEN spread_line > 0 THEN home_team WHEN spread_line < 0 THEN away_team
            WHEN home_moneyline < away_moneyline THEN home_team
            WHEN away_moneyline < home_moneyline THEN away_team END AS favorite,
       CASE WHEN spread_line > 0 THEN away_team WHEN spread_line < 0 THEN home_team
            WHEN home_moneyline < away_moneyline THEN away_team
            WHEN away_moneyline < home_moneyline THEN home_team END AS underdog,
       ABS(spread_line) AS points_favored_by,
       -spread_line AS home_spread,  -- sportsbook style: negative = favored (e.g. -3.5)
       spread_line AS away_spread,
       total_line AS over_under,
       ROUND((total_line + spread_line) / 2, 1) AS home_implied_points,
       ROUND((total_line - spread_line) / 2, 1) AS away_implied_points,
       home_moneyline, away_moneyline,
       ROUND(100 * home_raw / (home_raw + away_raw), 1) AS home_win_pct,
       ROUND(100 * away_raw / (home_raw + away_raw), 1) AS away_win_pct,
       ROUND(100 * (home_raw + away_raw - 1), 1) AS bookmaker_margin_pct,
       CASE WHEN home_score IS NULL THEN NULL
            WHEN home_score > away_score THEN home_team
            WHEN away_score > home_score THEN away_team ELSE 'TIE' END AS winner,
       CASE WHEN home_score IS NULL OR spread_line IS NULL OR spread_line = 0 THEN NULL
            WHEN home_score = away_score THEN 'T'
            WHEN (spread_line > 0) = (home_score > away_score) THEN 'W' ELSE 'L' END AS favorite_result
FROM base
;;
CREATE OR REPLACE VIEW {s}.team_games
COMMENT 'One row per team per game, from that team''s side: opponent, home/away, result, points, the team''s own spread (negative = favored), win probability, cover result and over/under result. Use for any per-team betting or results summary.'
AS
WITH sides AS (
  SELECT o.*, o.home_team AS team, o.away_team AS opponent, true AS is_home,
         o.home_score AS points_for, o.away_score AS points_against,
         o.home_spread AS team_spread, o.home_win_pct AS team_win_pct, o.home_implied_points AS team_implied_points
  FROM {s}.game_odds o
  UNION ALL
  SELECT o.*, o.away_team, o.home_team, false, o.away_score, o.home_score,
         o.away_spread, o.away_win_pct, o.away_implied_points
  FROM {s}.game_odds o
)
SELECT s.game_id, s.season, s.week, s.game_type, s.gameday, g.weekday,
       s.gametime,  -- kickoff, US Eastern, 'HH:MM'
       (g.weekday = 'Thursday' AND s.gametime >= '19:00') AS is_thursday_night,
       s.team, s.opponent, s.is_home,
       CASE WHEN g.location = 'Neutral' AND s.is_home THEN 'neutral site (designated home)'
            WHEN g.location = 'Neutral' THEN 'neutral site (designated away)'
            WHEN s.is_home THEN 'home' ELSE 'away' END AS home_away,
       g.stadium,
       concat(s.away_team, CASE WHEN g.location = 'Neutral' THEN ' vs ' ELSE ' at ' END, s.home_team) AS matchup,  -- 'BAL at KC'
       s.is_played, s.points_for, s.points_against,
       CASE WHEN NOT s.is_played THEN NULL WHEN s.points_for > s.points_against THEN 'W'
            WHEN s.points_for < s.points_against THEN 'L' ELSE 'T' END AS result,
       CASE WHEN s.is_played THEN concat(s.team, ' ', s.points_for, ', ', s.opponent, ' ', s.points_against)
            ELSE 'not played yet' END AS final_score,  -- e.g. 'KC 27, BAL 20'
       s.team_spread,  -- sportsbook style from this team's side: -3.5 = favored by 3.5, +3.5 = underdog
       CASE WHEN s.team_spread < 0 THEN 'favorite' WHEN s.team_spread > 0 THEN 'underdog'
            WHEN s.team_spread = 0 THEN 'pick' END AS betting_role,
       CASE WHEN s.team_spread < 0 THEN concat('favored by ', format_number(-s.team_spread, 1))
            WHEN s.team_spread > 0 THEN concat('underdog by ', format_number(s.team_spread, 1))
            WHEN s.team_spread = 0 THEN 'pick''em' END AS spread_text,
       s.team_win_pct, s.team_implied_points, s.over_under,
       s.points_for + s.points_against AS total_points,
       CASE WHEN NOT s.is_played OR s.team_spread IS NULL THEN NULL
            WHEN s.points_for + s.team_spread > s.points_against THEN 'covered'
            WHEN s.points_for + s.team_spread < s.points_against THEN 'did not cover'
            ELSE 'push' END AS spread_result,
       CASE WHEN NOT s.is_played OR s.over_under IS NULL THEN NULL
            WHEN s.points_for + s.points_against > s.over_under THEN 'over'
            WHEN s.points_for + s.points_against < s.over_under THEN 'under' ELSE 'push' END AS total_result
FROM sides s JOIN {s}.games g USING (game_id)
;;
CREATE OR REPLACE VIEW {s}.team_defense
COMMENT 'Team defense per season: totals, per-game values, and league ranks (1 = best defense, already oriented: fewest points/yards allowed, most sacks/takeaways). *_tied = how many teams share that value.'
AS
WITH g AS (  -- one row per team per game: the team's own defensive stats plus what its opponent gained
  SELECT t.season, t.season_type, t.team,
         o.passing_yards + o.sack_yards_lost AS pass_yds_net,  -- sack_yards_lost is negative
         o.rushing_yards, o.passing_tds + o.rushing_tds AS off_tds,
         o.passing_interceptions + o.fumbles_lost_total AS takeaways,
         t.def_sacks, t.def_interceptions, t.def_fumbles_forced, t.def_qb_hits, t.def_tackles_for_loss, t.def_tds
  FROM {s}.team_week_stats t
  JOIN {s}.team_week_stats o
    ON o.season = t.season AND o.week = t.week AND o.season_type = t.season_type
   AND o.team = t.opponent_team AND o.opponent_team = t.team
),
agg AS (
  SELECT g.season, g.season_type, g.team, COUNT(*) AS games,
         MAX(r.points_against) AS points_allowed,
         SUM(pass_yds_net + rushing_yards) AS yards_allowed, SUM(pass_yds_net) AS pass_yards_allowed,
         SUM(rushing_yards) AS rush_yards_allowed, SUM(off_tds) AS tds_allowed, SUM(takeaways) AS takeaways,
         SUM(def_sacks) AS sacks, SUM(def_interceptions) AS interceptions, SUM(def_fumbles_forced) AS forced_fumbles,
         SUM(def_qb_hits) AS qb_hits, SUM(def_tackles_for_loss) AS tackles_for_loss, SUM(def_tds) AS defensive_tds
  FROM g JOIN {s}.team_records r
    ON r.team = g.team AND r.season = g.season AND r.season_type = g.season_type
  GROUP BY g.season, g.season_type, g.team
),
pg AS (
  SELECT agg.*,
       ROUND(points_allowed / games, 2) AS points_allowed_per_game,
       ROUND(yards_allowed / games, 2) AS yards_allowed_per_game,
       ROUND(pass_yards_allowed / games, 2) AS pass_yards_allowed_per_game,
       ROUND(rush_yards_allowed / games, 2) AS rush_yards_allowed_per_game,
       ROUND(tds_allowed / games, 2) AS tds_allowed_per_game,
       ROUND(takeaways / games, 2) AS takeaways_per_game,
       ROUND(sacks / games, 2) AS sacks_per_game,
       ROUND(interceptions / games, 2) AS interceptions_per_game,
       ROUND(forced_fumbles / games, 2) AS forced_fumbles_per_game,
       ROUND(qb_hits / games, 2) AS qb_hits_per_game,
       COUNT(*) OVER (PARTITION BY season, season_type) AS teams
  FROM agg
)
SELECT pg.*,
       RANK() OVER (PARTITION BY season, season_type ORDER BY points_allowed_per_game ASC) AS points_allowed_rank,
       COUNT(*) OVER (PARTITION BY season, season_type, points_allowed_per_game) AS points_allowed_tied,
       RANK() OVER (PARTITION BY season, season_type ORDER BY yards_allowed_per_game ASC) AS yards_allowed_rank,
       COUNT(*) OVER (PARTITION BY season, season_type, yards_allowed_per_game) AS yards_allowed_tied,
       RANK() OVER (PARTITION BY season, season_type ORDER BY pass_yards_allowed_per_game ASC) AS pass_yards_allowed_rank,
       COUNT(*) OVER (PARTITION BY season, season_type, pass_yards_allowed_per_game) AS pass_yards_allowed_tied,
       RANK() OVER (PARTITION BY season, season_type ORDER BY rush_yards_allowed_per_game ASC) AS rush_yards_allowed_rank,
       COUNT(*) OVER (PARTITION BY season, season_type, rush_yards_allowed_per_game) AS rush_yards_allowed_tied,
       RANK() OVER (PARTITION BY season, season_type ORDER BY tds_allowed_per_game ASC) AS tds_allowed_rank,
       COUNT(*) OVER (PARTITION BY season, season_type, tds_allowed_per_game) AS tds_allowed_tied,
       RANK() OVER (PARTITION BY season, season_type ORDER BY takeaways_per_game DESC) AS takeaways_rank,
       COUNT(*) OVER (PARTITION BY season, season_type, takeaways_per_game) AS takeaways_tied,
       RANK() OVER (PARTITION BY season, season_type ORDER BY sacks_per_game DESC) AS sacks_rank,
       COUNT(*) OVER (PARTITION BY season, season_type, sacks_per_game) AS sacks_tied,
       RANK() OVER (PARTITION BY season, season_type ORDER BY interceptions_per_game DESC) AS interceptions_rank,
       COUNT(*) OVER (PARTITION BY season, season_type, interceptions_per_game) AS interceptions_tied,
       RANK() OVER (PARTITION BY season, season_type ORDER BY forced_fumbles_per_game DESC) AS forced_fumbles_rank,
       COUNT(*) OVER (PARTITION BY season, season_type, forced_fumbles_per_game) AS forced_fumbles_tied,
       RANK() OVER (PARTITION BY season, season_type ORDER BY qb_hits_per_game DESC) AS qb_hits_rank,
       COUNT(*) OVER (PARTITION BY season, season_type, qb_hits_per_game) AS qb_hits_tied
FROM pg
;;
CREATE OR REPLACE VIEW {s}.team_defense_ranks
COMMENT 'Team defense, one row per team per season per stat, with the league rank written out (1 = best defense). Easiest view to read for defense questions.'
AS
WITH u AS (
  SELECT season, season_type, team, games, teams,
    stack(10,
    1, 'Points allowed', CAST(points_allowed AS DOUBLE), points_allowed_per_game, points_allowed_rank, points_allowed_tied,
    2, 'Total yards allowed', CAST(yards_allowed AS DOUBLE), yards_allowed_per_game, yards_allowed_rank, yards_allowed_tied,
    3, 'Passing yards allowed (net)', CAST(pass_yards_allowed AS DOUBLE), pass_yards_allowed_per_game, pass_yards_allowed_rank, pass_yards_allowed_tied,
    4, 'Rushing yards allowed', CAST(rush_yards_allowed AS DOUBLE), rush_yards_allowed_per_game, rush_yards_allowed_rank, rush_yards_allowed_tied,
    5, 'Offensive TDs allowed', CAST(tds_allowed AS DOUBLE), tds_allowed_per_game, tds_allowed_rank, tds_allowed_tied,
    6, 'Takeaways', CAST(takeaways AS DOUBLE), takeaways_per_game, takeaways_rank, takeaways_tied,
    7, 'Sacks', CAST(sacks AS DOUBLE), sacks_per_game, sacks_rank, sacks_tied,
    8, 'Interceptions', CAST(interceptions AS DOUBLE), interceptions_per_game, interceptions_rank, interceptions_tied,
    9, 'Forced fumbles', CAST(forced_fumbles AS DOUBLE), forced_fumbles_per_game, forced_fumbles_rank, forced_fumbles_tied,
    10, 'QB hits', CAST(qb_hits AS DOUBLE), qb_hits_per_game, qb_hits_rank, qb_hits_tied) AS (stat_order, stat, total, per_game, rank, teams_tied)
  FROM {s}.team_defense
)
SELECT season, season_type, team, games, stat_order, stat, total, per_game, rank,
       concat(IF(teams_tied > 1, 'tied for ', ''), rank,
              CASE WHEN rank % 100 BETWEEN 11 AND 13 THEN 'th' WHEN rank % 10 = 1 THEN 'st'
                   WHEN rank % 10 = 2 THEN 'nd' WHEN rank % 10 = 3 THEN 'rd' ELSE 'th' END,
              ' of ', teams) AS rank_text,  -- e.g. '5th of 32', 'tied for 11th of 32'
       CASE WHEN rank <= teams / 4 THEN 'top of the league' WHEN rank > teams * 3 / 4 THEN 'bottom of the league'
            ELSE 'middle of the league' END AS tier
FROM u
;;
CREATE OR REPLACE VIEW {s}.injury_status
COMMENT 'Latest official injury report entry per player for the current season.'
AS
WITH cur AS (SELECT MAX(season) AS cur_season FROM {s}.injuries)
SELECT gsis_id AS player_id, MAX_BY(full_name, week) AS player_name, MAX_BY(team, week) AS team,
       MAX_BY(position, week) AS position, CAST(MAX(week) AS INT) AS report_week,
       MAX_BY(report_status, week) AS game_status,          -- Out, Doubtful, Questionable, or NULL
       MAX_BY(practice_status, week) AS practice_status,
       MAX_BY(report_primary_injury, week) AS injury,
       CAST(MAX(season) AS INT) AS season
FROM {s}.injuries, cur
WHERE injuries.season = cur.cur_season AND gsis_id IS NOT NULL
GROUP BY gsis_id
;;
CREATE OR REPLACE VIEW {s}.td_scorer_outlook
COMMENT 'Anytime-touchdown outlook for every QB/RB/WR/TE in each team''s next game: season and recent TD rates, red-zone usage, opponent TDs allowed to the position, injury status, and a simple estimated probability.'
AS
WITH cur AS (SELECT MAX(season) AS cur_season FROM {s}.player_week_stats),
sides AS (
  SELECT game_id, season, week, gameday, home_team AS team, away_team AS opponent, home_score FROM {s}.games
  UNION ALL
  SELECT game_id, season, week, gameday, away_team, home_team, home_score FROM {s}.games
),
next_game AS (
  SELECT * FROM (
    SELECT s.*, ROW_NUMBER() OVER (PARTITION BY team ORDER BY week) AS rn
    FROM sides s, cur WHERE s.season = cur.cur_season AND s.home_score IS NULL)
  WHERE rn = 1
),
pw AS (
  SELECT p.*, rushing_tds + receiving_tds AS tds,
         ROW_NUMBER() OVER (PARTITION BY player_id ORDER BY week DESC) AS recency
  FROM {s}.player_week_stats p, cur
  WHERE p.season = cur.cur_season AND p.season_type = 'REG' AND p.position IN ('QB', 'RB', 'WR', 'TE')
),
player AS (
  SELECT player_id, MAX_BY(player_display_name, week) AS player_name, MAX_BY(position, week) AS position,
         MAX_BY(team, week) AS team, COUNT(*) AS games, SUM(tds) AS season_tds,
         SUM(CASE WHEN recency <= 4 THEN tds END) AS last4_tds,
         COUNT(CASE WHEN recency <= 4 THEN 1 END) AS last4_games,
         MAX(week) AS last_played_week,
         SUM(carries) AS carries, SUM(targets) AS targets
  FROM pw GROUP BY player_id
),
rz AS (
  SELECT id AS player_id, COUNT(*) AS red_zone_touches FROM (
    SELECT rusher_id AS id FROM {s}.plays, cur WHERE plays.season = cur.cur_season AND season_type = 'REG' AND in_red_zone AND play_type = 'run'
    UNION ALL
    SELECT receiver_id FROM {s}.plays, cur WHERE plays.season = cur.cur_season AND season_type = 'REG' AND in_red_zone AND play_type = 'pass' AND receiver_id IS NOT NULL
  ) GROUP BY id
),
allowed AS (  -- TDs a defense allows to each position, per game
  SELECT opponent_team AS defense, position, SUM(tds) / COUNT(DISTINCT game_id) AS allowed_per_game
  FROM pw GROUP BY opponent_team, position
),
league AS (   -- league-average TDs per team-game by position
  SELECT position, SUM(tds) / COUNT(DISTINCT game_id, team) AS league_per_game FROM pw GROUP BY position
),
scored AS (
  SELECT pl.*, ng.game_id AS next_game_id, ng.week AS next_week, ng.gameday AS next_gameday, ng.opponent,
         ROUND(pl.season_tds / pl.games, 2) AS season_tds_per_game,
         ROUND(pl.last4_tds / NULLIF(pl.last4_games, 0), 2) AS last4_tds_per_game,
         ROUND(COALESCE(rz.red_zone_touches, 0) / pl.games, 2) AS red_zone_touches_per_game,
         ROUND(a.allowed_per_game, 2) AS opp_tds_allowed_per_game_to_position,
         ROUND(LEAST(GREATEST(COALESCE(a.allowed_per_game / NULLIF(lg.league_per_game, 0), 1), 0.6), 1.6), 2)
           AS opponent_factor,
         inj.game_status, inj.injury, inj.report_week,
         ng.week - pl.last_played_week AS weeks_since_last_game
  FROM player pl
  JOIN next_game ng ON pl.team = ng.team
  LEFT JOIN rz ON rz.player_id = pl.player_id
  LEFT JOIN allowed a ON a.defense = ng.opponent AND a.position = pl.position
  LEFT JOIN league lg ON lg.position = pl.position
  LEFT JOIN {s}.injury_status inj ON inj.player_id = pl.player_id
)
SELECT player_id, player_name, position, team, opponent, next_week, next_gameday, next_game_id,
       games, season_tds, season_tds_per_game, last4_tds, last4_tds_per_game, red_zone_touches_per_game,
       opp_tds_allowed_per_game_to_position, opponent_factor,
       CASE WHEN report_week = next_week THEN game_status END AS game_status,
       CASE WHEN report_week = next_week THEN injury END AS injury,
       weeks_since_last_game,
       -- Estimated chance of scoring at least one TD. Fitted on 2024 and checked on 2025
       -- (well calibrated up to ~50%): expected TDs = 0.06 + 0.8 x season TD rate shrunk toward
       -- the position average (2 games of prior). Recent form and opponent defense did not improve
       -- the fit, so they are shown above as context only. Discounted for injury status.
       ROUND(100 * (1 - EXP(-(0.06 + 0.8 * (season_tds + 2 * CASE position WHEN 'QB' THEN 0.12
                                                                     WHEN 'RB' THEN 0.35
                                                                     WHEN 'WR' THEN 0.28
                                                                     ELSE 0.22 END) / (games + 2))))
             * CASE WHEN report_week = next_week AND game_status = 'Out' THEN 0
                    WHEN report_week = next_week AND game_status = 'Doubtful' THEN 0.25
                    WHEN report_week = next_week AND game_status = 'Questionable' THEN 0.85
                    WHEN weeks_since_last_game > 2 THEN 0.5 ELSE 1 END, 1) AS est_anytime_td_pct
FROM scored
