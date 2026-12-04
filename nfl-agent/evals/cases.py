"""Evaluation questions for the NFL agent.

Each case has a question and a `golden` SQL query, written independently of the agent
(mostly against the raw tables), whose first row holds the facts a correct answer must
contain. The runner re-computes the golden query on every run, so cases stay correct as
data refreshes. Column naming decides how a value is checked (see run_evals.py):

  team*    team abbreviation: the answer may use the abbreviation, nickname or full name
  name*    person's name: matched case-insensitively
  _*       not checked (context for humans reading the results)
  (every row the golden query returns is checked, so use LIMIT for "top N" questions)
  other    numbers: integers must match exactly; decimals within 0.051 or 0.5%

kind="declines": the answer must say the data cannot answer it (no golden query).
"""

S = "workspace.nfl"

CASES = [
    # ---- Tier 1: single lookup ----
    dict(id="lamar_2024_pass_tds", tier=1,
         q="How many passing touchdowns did Lamar Jackson throw in the 2024 regular season?",
         golden=f"SELECT passing_tds FROM {S}.player_season_stats WHERE season=2024 AND player_display_name='Lamar Jackson'"),
    dict(id="allen_qb_2023_rush_yds", tier=1,
         q="How many rushing yards did quarterback Josh Allen have in the 2023 regular season?",
         golden=f"SELECT rushing_yards FROM {S}.player_season_stats WHERE season=2023 AND player_display_name='Josh Allen' AND position='QB'"),
    dict(id="sb_2020_result", tier=1,
         q="Who won the Super Bowl at the end of the 2020 season, and what was the score?",
         golden=f"""SELECT CASE WHEN home_score>away_score THEN home_team ELSE away_team END AS team_winner,
                    GREATEST(home_score,away_score) AS winner_pts, LEAST(home_score,away_score) AS loser_pts
                    FROM {S}.games WHERE season=2020 AND game_type='SB'"""),
    dict(id="niners_2019_total_wins", tier=1,
         q="How many games did the San Francisco 49ers win in the 2019 season, including the playoffs?",
         golden=f"""SELECT COUNT(*) AS wins FROM {S}.games WHERE season=2019 AND home_score IS NOT NULL AND
                    ((home_team='SF' AND home_score>away_score) OR (away_team='SF' AND away_score>home_score))"""),
    dict(id="mahomes_injury", tier=1, kind="declines",
         q="Is Patrick Mahomes injured right now?"),

    # ---- Tier 2: leaders and rankings ----
    dict(id="rush_td_leader_2023", tier=2,
         q="Who led the NFL in rushing touchdowns in the 2023 regular season, and how many did he score?",
         golden=f"SELECT player_display_name AS name, rushing_tds FROM {S}.player_season_stats WHERE season=2023 ORDER BY rushing_tds DESC LIMIT 1"),
    dict(id="wr_playoff_yds_2025", tier=2,
         q="Which wide receiver had the most receiving yards in the 2025 playoffs?",
         golden=f"SELECT player_display_name AS name, receiving_yards FROM {S}.player_postseason_stats WHERE season=2025 AND position='WR' ORDER BY receiving_yards DESC LIMIT 1"),
    dict(id="most_points_2025", tier=2,
         q="Which team scored the most points in the 2025 regular season, and how many?",
         golden=f"""SELECT team, SUM(pts) AS points FROM (
                      SELECT home_team team, home_score pts FROM {S}.games WHERE season=2025 AND game_type='REG'
                      UNION ALL SELECT away_team, away_score FROM {S}.games WHERE season=2025 AND game_type='REG')
                    GROUP BY team ORDER BY points DESC LIMIT 1"""),
    dict(id="fewest_allowed_2025", tier=2,
         q="Which team allowed the fewest points in the 2025 regular season, and how many?",
         golden=f"""SELECT team, SUM(pa) AS points_allowed FROM (
                      SELECT home_team team, away_score pa FROM {S}.games WHERE season=2025 AND game_type='REG'
                      UNION ALL SELECT away_team, home_score FROM {S}.games WHERE season=2025 AND game_type='REG')
                    GROUP BY team ORDER BY points_allowed ASC LIMIT 1"""),
    dict(id="sack_leader_2025", tier=2,
         q="Who led the NFL in sacks in the 2025 regular season, and how many?",
         golden=f"SELECT player_display_name AS name, def_sacks FROM {S}.player_season_stats WHERE season=2025 ORDER BY def_sacks DESC LIMIT 1"),
    dict(id="ypc_leader_2025", tier=2,
         q="Among running backs with at least 150 carries in the 2025 regular season, who had the highest yards per carry?",
         golden=f"""SELECT player_display_name AS name, ROUND(rushing_yards/carries,2) AS ypc FROM {S}.player_season_stats
                    WHERE season=2025 AND position='RB' AND carries>=150 ORDER BY rushing_yards/carries DESC LIMIT 1"""),
    dict(id="single_game_pass_yds_2024", tier=2,
         q="What was the most passing yards by one player in a single regular-season game in 2024, and who did it?",
         golden=f"SELECT player_display_name AS name, passing_yards FROM {S}.player_week_stats WHERE season=2024 AND season_type='REG' ORDER BY passing_yards DESC LIMIT 1"),

    # ---- Tier 3: derived records and splits ----
    dict(id="bills_close_games", tier=3,
         q="What is the Buffalo Bills' regular-season record in games decided by 3 points or fewer since 2020?",
         golden=f"""SELECT COUNT_IF((home_team='BUF' AND result>0) OR (away_team='BUF' AND result<0)) AS wins,
                           COUNT_IF((home_team='BUF' AND result<0) OR (away_team='BUF' AND result>0)) AS losses
                    FROM {S}.games WHERE season>=2020 AND game_type='REG' AND 'BUF' IN (home_team,away_team) AND ABS(result)<=3"""),
    dict(id="most_improved_2025", tier=3,
         q="Which team improved its regular-season win total the most from 2024 to 2025, and by how many wins?",
         golden=f"""WITH r AS (SELECT season, team, COUNT_IF(pf>pa) w FROM (
                      SELECT season, home_team team, home_score pf, away_score pa FROM {S}.games WHERE game_type='REG' AND season IN (2024,2025)
                      UNION ALL SELECT season, away_team, away_score, home_score FROM {S}.games WHERE game_type='REG' AND season IN (2024,2025))
                    GROUP BY 1,2)
                    SELECT b.team, b.w-a.w AS improvement FROM r a JOIN r b ON a.team=b.team AND a.season=2024 AND b.season=2025
                    ORDER BY improvement DESC LIMIT 1"""),
    dict(id="qb_wins_vs_kc", tier=3,
         q="Which quarterback has the most wins as a starter against the Kansas City Chiefs since 2018, including playoffs, and how many?",
         golden=f"""SELECT qb AS name, COUNT(*) AS wins FROM (
                      SELECT CASE WHEN home_team='KC' THEN away_qb_name ELSE home_qb_name END qb,
                             CASE WHEN home_team='KC' THEN away_score>home_score ELSE home_score>away_score END won
                      FROM {S}.games WHERE season>=2018 AND 'KC' IN (home_team,away_team) AND home_score IS NOT NULL)
                    WHERE won GROUP BY qb ORDER BY wins DESC LIMIT 1"""),
    dict(id="mahomes_playoff_record", tier=3,
         q="What is Patrick Mahomes' career playoff record as a starting quarterback?",
         golden=f"""SELECT COUNT_IF((home_qb_name='Patrick Mahomes' AND home_score>away_score) OR (away_qb_name='Patrick Mahomes' AND away_score>home_score)) AS wins,
                           COUNT_IF((home_qb_name='Patrick Mahomes' AND home_score<away_score) OR (away_qb_name='Patrick Mahomes' AND away_score<home_score)) AS losses
                    FROM {S}.games WHERE game_type<>'REG' AND home_score IS NOT NULL AND 'Patrick Mahomes' IN (home_qb_name, away_qb_name)"""),
    dict(id="chase_vs_ravens", tier=3,
         q="How many receiving yards does Ja'Marr Chase have in his career against the Baltimore Ravens, counting regular season and playoffs, and in how many games?",
         golden=f"""SELECT SUM(receiving_yards) AS yards, COUNT(*) AS games FROM {S}.player_week_stats
                    WHERE player_display_name LIKE 'Ja_Marr Chase' AND opponent_team='BAL'"""),
    dict(id="saquon_100yd_2024", tier=3,
         q="How many games did Saquon Barkley rush for 100 or more yards in 2024, including the playoffs?",
         golden=f"SELECT COUNT(*) AS games FROM {S}.player_week_stats WHERE season=2024 AND player_display_name='Saquon Barkley' AND rushing_yards>=100"),
    dict(id="ot_games_2024", tier=3,
         q="How many regular-season games went to overtime in 2024?",
         golden=f"SELECT COUNT(*) AS games FROM {S}.games WHERE season=2024 AND game_type='REG' AND overtime=1"),
    dict(id="home_win_pct_2024", tier=3,
         q="What percentage of 2024 regular-season games did the home team win? Give one decimal place.",
         golden=f"SELECT ROUND(100*AVG(CASE WHEN home_score>away_score THEN 1 ELSE 0 END),1) AS pct FROM {S}.games WHERE season=2024 AND game_type='REG'"),
    dict(id="big_fav_upsets_2025", tier=3,
         q="In the 2025 regular season, how many games did a team favored by 7 or more points lose outright?",
         golden=f"""SELECT COUNT(*) AS upsets FROM {S}.games WHERE season=2025 AND game_type='REG' AND home_score IS NOT NULL AND
                    ((spread_line>=7 AND home_score<away_score) OR (spread_line<=-7 AND away_score<home_score))"""),
    dict(id="lions_one_score_2025", tier=3,
         q="What was the Detroit Lions' record in one-score games (decided by 8 points or fewer) in the 2025 regular season?",
         golden=f"""SELECT COUNT_IF((home_team='DET' AND result>0) OR (away_team='DET' AND result<0)) AS wins,
                           COUNT_IF((home_team='DET' AND result<0) OR (away_team='DET' AND result>0)) AS losses
                    FROM {S}.games WHERE season=2025 AND game_type='REG' AND 'DET' IN (home_team,away_team) AND ABS(result)<=8"""),

    # ---- Tier 4: play-by-play definitions and cross-table joins ----
    dict(id="drafted_2025_rushers", tier=4,
         q="Who are the top 3 rushers this season among players drafted in 2025, with their rushing yards?",
         golden=f"""SELECT s.player_display_name AS name, s.rushing_yards FROM {S}.player_season_stats s
                    JOIN {S}.players p ON s.player_id=p.gsis_id
                    WHERE s.season=(SELECT MAX(season) FROM {S}.player_season_stats) AND p.draft_year=2025
                    ORDER BY s.rushing_yards DESC LIMIT 3"""),
    dict(id="lions_4th_down_2025", tier=4,
         q="How many times did the Detroit Lions go for it on fourth down in 2025, and what percentage did they convert?",
         golden=f"""SELECT COUNT(*) AS attempts, ROUND(100*AVG(fourth_down_converted),1) AS pct FROM {S}.play_by_play
                    WHERE season=2025 AND posteam='DET' AND down=4 AND play_type IN ('pass','run')"""),
    dict(id="most_4th_attempts_2025", tier=4,
         q="Which team went for it on fourth down the most in the 2025 regular season, and how many times?",
         golden=f"""SELECT posteam AS team, COUNT(*) AS attempts FROM {S}.play_by_play
                    WHERE season=2025 AND season_type='REG' AND down=4 AND play_type IN ('pass','run')
                    GROUP BY posteam ORDER BY attempts DESC LIMIT 1"""),
    dict(id="third_down_epa_2025", tier=4,
         q="Among quarterbacks with at least 100 third-down dropbacks in 2025, who had the highest EPA per dropback on third down?",
         golden=f"""SELECT p.display_name AS name FROM {S}.play_by_play b JOIN {S}.players p
                      ON COALESCE(b.passer_player_id, b.rusher_player_id)=p.gsis_id
                    WHERE b.season=2025 AND b.down=3 AND b.qb_dropback=1 AND b.epa IS NOT NULL
                    GROUP BY p.display_name HAVING COUNT(*)>=100 ORDER BY AVG(b.epa) DESC LIMIT 1"""),
    dict(id="third_down_rate_2025", tier=4,
         q="Which team had the best third-down conversion rate in the 2025 regular season? Give the rate as a percentage.",
         golden=f"""SELECT posteam AS team, ROUND(100*AVG(third_down_converted),1) AS pct FROM {S}.play_by_play
                    WHERE season=2025 AND season_type='REG' AND down=3 AND play_type IN ('pass','run')
                      AND COALESCE(qb_kneel,0)=0 AND COALESCE(qb_spike,0)=0
                    GROUP BY posteam ORDER BY pct DESC LIMIT 1"""),
    dict(id="fg_50_plus_2025", tier=4,
         q="Which kicker made the most field goals of 50 or more yards in the 2025 regular season, and how many?",
         # three kickers tie at the top, so a correct answer names all of them
         golden=f"""WITH k AS (SELECT p.display_name AS name, COUNT(*) AS made FROM {S}.play_by_play b
                      JOIN {S}.players p ON b.kicker_player_id=p.gsis_id
                      WHERE b.season=2025 AND b.season_type='REG' AND b.field_goal_result='made' AND b.kick_distance>=50
                      GROUP BY p.display_name)
                    SELECT name, made FROM k WHERE made=(SELECT MAX(made) FROM k) ORDER BY name"""),
    dict(id="red_zone_tds_2025", tier=4,
         q="Which team scored the most offensive touchdowns on plays starting inside the opponent's 20-yard line in the 2025 regular season, and how many?",
         golden=f"""SELECT posteam AS team, COUNT(*) AS tds FROM {S}.play_by_play
                    WHERE season=2025 AND season_type='REG' AND yardline_100<=20 AND touchdown=1 AND td_team=posteam
                      AND play_type IN ('pass','run')
                    GROUP BY posteam ORDER BY tds DESC LIMIT 1"""),
    dict(id="position_scoring_vs_ten_2026", tier=4,
         q="What position (running back, wide receiver, etc.) scores the most against the 2026 Tennessee Titans?",
         # top two positions by touchdowns (they may tie); the answer must report both counts
         golden=f"""SELECT position AS _pos, SUM(rushing_tds + receiving_tds) AS tds FROM {S}.player_week_stats
                    WHERE season=2026 AND season_type='REG' AND opponent_team='TEN'
                    GROUP BY position ORDER BY tds DESC LIMIT 2"""),
    dict(id="oldest_qb_start_2025", tier=4,
         q="Who was the oldest quarterback to start a game in the 2025 regular season?",
         golden=f"""SELECT p.display_name AS name FROM (
                      SELECT home_qb_id qb FROM {S}.games WHERE season=2025 AND game_type='REG' AND home_score IS NOT NULL
                      UNION SELECT away_qb_id FROM {S}.games WHERE season=2025 AND game_type='REG' AND home_score IS NOT NULL) g
                    JOIN {S}.players p ON g.qb=p.gsis_id ORDER BY p.birth_date ASC LIMIT 1"""),

    # ---- Tier 5: upcoming games (references recompute each week from the raw games table) ----
    dict(id="next_game_win_prob_kc", tier=5,
         q="Which team is more likely to win the Kansas City Chiefs' next game, and what is their win probability?",
         golden=f"""WITH g AS (SELECT * FROM {S}.games WHERE home_score IS NULL AND home_moneyline IS NOT NULL
                                AND 'KC' IN (home_team, away_team) ORDER BY gameday LIMIT 1),
                    p AS (SELECT *, CASE WHEN home_moneyline<0 THEN -home_moneyline/(-home_moneyline+100.0) ELSE 100.0/(home_moneyline+100.0) END h,
                                    CASE WHEN away_moneyline<0 THEN -away_moneyline/(-away_moneyline+100.0) ELSE 100.0/(away_moneyline+100.0) END a FROM g)
                    SELECT CASE WHEN h>a THEN home_team ELSE away_team END AS team,
                           ROUND(100*GREATEST(h,a)/(h+a),1) AS win_pct FROM p"""),
    dict(id="next_game_spread_buf", tier=5,
         q="Who is favored in the Buffalo Bills' next game, and by how many points?",
         golden=f"""SELECT CASE WHEN spread_line>0 THEN home_team ELSE away_team END AS team, ABS(spread_line) AS points
                    FROM {S}.games WHERE home_score IS NULL AND spread_line IS NOT NULL AND spread_line<>0
                      AND 'BUF' IN (home_team, away_team) ORDER BY gameday LIMIT 1"""),
    dict(id="thursday_night_spread_la", tier=5,
         q="What is the Los Angeles Rams' record and average point spread in Thursday night games since the 2024 season?",
         # golden computed from raw games, independent of team_games. The spread is signed from the Rams'
         # side; ABS of that average is compared (averaging ABS(spread) per game gives 3.9, which is wrong).
         golden=f"""SELECT COUNT_IF(ps > pa) AS wins, COUNT_IF(ps < pa) AS losses, ROUND(ABS(AVG(sp)), 1) AS avg_spread
                    FROM (SELECT IF(home_team='LA', home_score, away_score) AS ps, IF(home_team='LA', away_score, home_score) AS pa,
                                 IF(home_team='LA', -spread_line, spread_line) AS sp
                          FROM {S}.games WHERE 'LA' IN (home_team, away_team) AND season >= 2024
                            AND weekday='Thursday' AND gametime >= '19:00' AND home_score IS NOT NULL)"""),
    dict(id="thursday_night_compare_kc_la", tier=5,
         q="Compare the results of the Los Angeles Rams and the Kansas City Chiefs for Thursday Night Football games "
           "for the past 3 years (betting spreads, totals, final results).",
         golden=f"""SELECT t.team_name AS team, COUNT_IF(ps > pa) AS wins, COUNT_IF(ps < pa) AS losses
                    FROM (SELECT tm, IF(home_team=tm, home_score, away_score) AS ps, IF(home_team=tm, away_score, home_score) AS pa
                          FROM {S}.games CROSS JOIN (SELECT explode(array('KC','LA')) AS tm)
                          WHERE tm IN (home_team, away_team) AND season BETWEEN 2024 AND 2026
                            AND weekday='Thursday' AND gametime >= '19:00' AND home_score IS NOT NULL) x
                    JOIN {S}.teams t ON t.team_abbr = x.tm GROUP BY t.team_name"""),
    dict(id="defense_rank_la_2026", tier=4,
         q="What are the defensive stats and rankings for the 2026 Rams?",
         # golden from raw tables (independent of team_defense): points allowed per game and its rank,
         # and sacks per game rank, both out of 32 with 1 = best
         golden=f"""WITH pa AS (SELECT team, points_against / games AS ppg FROM {S}.team_records
                                 WHERE season=2026 AND season_type='REG'),
                         sk AS (SELECT team, def_sacks / games AS spg, def_qb_hits / games AS qbh FROM {S}.team_season_stats
                                 WHERE season=2026 AND season_type='REG'),
                         r AS (SELECT pa.team, ROUND(ppg, 1) AS ppg, RANK() OVER (ORDER BY ppg) AS ppg_rank,
                                      RANK() OVER (ORDER BY spg DESC) AS sacks_rank,
                                      RANK() OVER (ORDER BY qbh DESC) AS qb_hits_rank
                               FROM pa JOIN sk USING (team))
                    SELECT ppg, ppg_rank, sacks_rank, qb_hits_rank FROM r WHERE team = 'LA'"""),
    dict(id="defense_rank_ari_2026", tier=4,
         q="How does the 2026 Arizona Cardinals defense rank in the league?",
         # golden from raw tables (independent of team_defense): points allowed per game and its rank,
         # and sacks per game rank, both out of 32 with 1 = best
         golden=f"""WITH pa AS (SELECT team, points_against / games AS ppg FROM {S}.team_records
                                 WHERE season=2026 AND season_type='REG'),
                         sk AS (SELECT team, def_sacks / games AS spg, def_qb_hits / games AS qbh FROM {S}.team_season_stats
                                 WHERE season=2026 AND season_type='REG'),
                         r AS (SELECT pa.team, ROUND(ppg, 1) AS ppg, RANK() OVER (ORDER BY ppg) AS ppg_rank,
                                      RANK() OVER (ORDER BY spg DESC) AS sacks_rank,
                                      RANK() OVER (ORDER BY qbh DESC) AS qb_hits_rank
                               FROM pa JOIN sk USING (team))
                    SELECT ppg, ppg_rank, sacks_rank, qb_hits_rank FROM r WHERE team = 'ARI'"""),
    dict(id="next_game_td_scorer_det", tier=5,
         q="Who is most likely to score a touchdown in the Detroit Lions' next game?",
         # checks that the agent reads the outlook view rather than inventing its own method
         golden=f"""SELECT o.player_name AS name FROM {S}.td_scorer_outlook o
                    JOIN (SELECT next_game_id FROM {S}.td_scorer_outlook WHERE team='DET' LIMIT 1) g USING (next_game_id)
                    ORDER BY est_anytime_td_pct DESC LIMIT 1"""),
    dict(id="next_game_out_kc", tier=5,
         q="Which Kansas City Chiefs players are listed as Out for their next game?",
         golden=f"""SELECT i.full_name AS name FROM {S}.injuries i
                    WHERE i.team='KC' AND i.report_status='Out' AND i.season=(SELECT MAX(season) FROM {S}.games WHERE home_score IS NOT NULL)
                      AND i.week=(SELECT MIN(week) FROM {S}.games WHERE home_score IS NULL AND 'KC' IN (home_team, away_team)
                                    AND season=(SELECT MAX(season) FROM {S}.games WHERE home_score IS NOT NULL))
                    ORDER BY name LIMIT 5"""),
]
