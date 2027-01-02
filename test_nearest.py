import unittest
from cueseam import nearest_start

class Nearest(unittest.TestCase):
    def test_legal_projection(self):
        slots = {"starts_ms":[[10,20],[30,40]]}
        for t in range(60):
            expected = min([*range(10,21),*range(30,41)],key=lambda x:abs(t-x))
            self.assertEqual(nearest_start(slots,t),
                             dict(start_ms=expected,requested_ms=t,shift_ms=expected-t))

    def test_no_room(self):
        self.assertIsNone(nearest_start({"starts_ms":[]},1)["start_ms"])

    def test_direction(self):
        slots = {"starts_ms":[[5,10],[20,30]]}
        self.assertEqual(nearest_start(slots,11,"after")["start_ms"],20)
        self.assertEqual(nearest_start(slots,19,"before")["start_ms"],10)
        self.assertIsNone(nearest_start(slots,31,"after")["start_ms"])

    def test_limit(self):
        slots = {"starts_ms":[[0,3],[12,13]]}
        self.assertEqual(nearest_start(slots,5,"after",7)["start_ms"],12)
        rejected = nearest_start(slots,5,"after",6)
        self.assertIsNone(rejected["start_ms"])
        self.assertEqual(rejected["rejected_start_ms"],12)
        self.assertEqual(nearest_start(slots,2,max_shift=0)["start_ms"],2)

    def test_fractional_grid(self):
        slots = {"starts_ms":[[33,33],[35,300]]}
        self.assertEqual(nearest_start(slots,33,fps="30000/1001")["frame"],2)
        self.assertIsNone(nearest_start(slots,33,"before",fps="30000/1001")["frame"])
        slots = {"starts_ms":[[0,10**10]]}
        self.assertEqual(nearest_start(slots,60,fps=25)["frame"],1)
        self.assertIsNone(nearest_start(slots,33,max_shift=0,fps="30000/1001")["frame"])
        self.assertEqual(nearest_start(slots,1001000000,fps="30000/1001")["frame"],30000000)

    def test_title_source(self):
        from cueseam import insertion_source
        keep = [(10,20),(30,40),(80,90)]
        rows = insertion_source(keep,8,16)
        self.assertEqual([r["source_ms"] for r in rows],[[18,20],[30,40],[80,84]])
        self.assertEqual(insertion_source(keep,10,10),
                         [dict(segment=2,source_ms=[30,40],output_ms=[10,20])])
        self.assertEqual(insertion_source(keep,None,10),[])

    def test_crossing_count(self):
        from cueseam import limit_crossings
        cuts = [4,7,8,12,13,17]
        for length in range(1,18):
            for cap in range(4):
                slots = dict(starts_ms=[[0,5],[9,15]],duration_ms=length)
                out = limit_crossings(slots,cuts,cap)
                starts = [t for a,b in out["starts_ms"] for t in range(a,b+1)]
                expected = [t for t in range(16) if not 6<=t<=8 and
                            sum(t<x<t+length for x in cuts)<=cap]
                self.assertEqual(starts,expected)
                self.assertEqual(out["choices"],len(expected))

    def test_cut_buffer(self):
        from cueseam import insert_slots
        self.assertEqual(insert_slots([],100,10,padding=3,cuts=[50],cut_padding=8)["starts_ms"],
                         [[3,32],[58,87]])
        self.assertEqual(insert_slots([],100,10,padding=9,cuts=[50],cut_padding=0)["starts_ms"],
                         [[9,40],[50,81]])

    def test_failure_reason(self):
        slots = {"starts_ms":[[1,9]]}
        self.assertEqual(nearest_start(slots,5,fps=25)["reason"],"frame_grid")
        self.assertEqual(nearest_start(slots,10,"after",fps=25)["reason"],"direction")
        self.assertEqual(nearest_start({"starts_ms":[]},10)["reason"],"no_space")
        self.assertEqual(nearest_start(slots,10,max_shift=0)["reason"],"shift_limit")

    def test_rank_distinct_windows(self):
        from cueseam import ranked_windows
        slots = {"starts_ms":[[0,40],[79,81],[90,100],[110,130]]}
        picks = ranked_windows(slots,60,3,fps=25)
        self.assertEqual([r["start_ms"] for r in picks],[40,80,120])
        self.assertEqual([r["start_ms"] for r in ranked_windows(slots,60,3,"after",25)],[79])

    def test_edit_handles(self):
        from cueseam import ranked_windows
        slots = {"starts_ms":[[0,200]]}
        result = ranked_windows(slots,80,1,"after",70)[0]
        self.assertEqual(result["movement"],dict(unit="ms",earlier=0,later=70))
        result = ranked_windows(slots,80,1,"either",70,"30000/1001")[0]
        self.assertEqual(result["movement"],dict(unit="frames",earlier=1,later=2))

    def test_source_request(self):
        from cueseam import output_time
        keep = [(10,20),(30,40)]
        self.assertEqual(output_time(keep,30),10)
        self.assertEqual(output_time(keep,39),19)
        for t in (9,20,29,40):
            with self.assertRaises(ValueError):
                output_time(keep,t)

    def test_snapping(self):
        from cueseam import snap_source
        keep = [(0,10),(21,30)]
        self.assertEqual(snap_source(keep,15,"nearest"),9)
        self.assertEqual(snap_source(keep,15,"after"),21)
        self.assertEqual(snap_source(keep,21,"before"),21)
        with self.assertRaises(ValueError):
            snap_source(keep,30,"after")

    def test_source_limit(self):
        from cueseam import snap_source
        keep = [(0,10),(90,110)]
        self.assertEqual(snap_source(keep,20,"before",11),9)
        with self.assertRaisesRegex(ValueError,"tolerance"):
            snap_source(keep,20,"after",11)
        self.assertEqual(snap_source(keep,90,"nearest",0),90)

    def test_displacement_across_cut(self):
        from cueseam import insertion_source, source_displacement
        choice = dict(source_spans=insertion_source([(0,10),(90,100)],11,3),
                      requested_source_ms=8,source_adjustment_ms=0,shift_ms=3)
        self.assertEqual(source_displacement(choice),dict(start_ms=91,shift_ms=83,cut_delta_ms=80))
        self.assertIsNone(source_displacement(dict(source_spans=[])))

    def test_alternative_traces(self):
        from cueseam import trace_choice, ranked_windows
        choices = ranked_windows({"starts_ms":[[1,5],[11,14]]},8,2)
        for row in choices:
            trace_choice(row,[(0,10),(90,100)],2,8,8)
        self.assertEqual([r["source_displacement"]["shift_ms"] for r in choices],[-3,83])
        self.assertEqual([r["source_spans"][0]["segment"] for r in choices],[1,2])

    def test_source_window(self):
        from cueseam import within_source
        slots = dict(starts_ms=[[0,7],[9,17]],duration_ms=3)
        keep = [(0,10),(80,90)]
        self.assertEqual(within_source(slots,keep,6,84)["starts_ms"],[[6,7],[9,11]])
        self.assertEqual(within_source(slots,keep,10,80)["choices"],0)
        with self.assertRaises(ValueError):
            within_source(slots,keep,10,9)

    def test_window_failures(self):
        from cueseam import within_source
        slots = dict(starts_ms=[[0,2]],duration_ms=3)
        for a,b,reason in [(10,20,"source_removed"),(8,11,"source_short"),(5,10,"source_conflict")]:
            out = within_source(slots,[(0,10),(20,30)],a,b)
            self.assertEqual(nearest_start(out,0)["reason"],reason)

    def test_longest_feasible(self):
        from cueseam import longest_insert, insert_slots, within_source
        def build(length):
            return within_source(insert_slots([],100,length,cuts=[40],padding=2),
                                 [(0,40),(100,160)],30,140)
        self.assertEqual(longest_insert(100,build),dict(duration_ms=38,start_ms=42))
        self.assertEqual(longest_insert(2,lambda n:insert_slots([],2,n,padding=2)),
                         dict(duration_ms=0,start_ms=None))

    def test_insert_gate(self):
        import io, contextlib, json, cueseam
        from pathlib import Path
        root = Path(__file__).parent / "examples"
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(cueseam.main([str(root/"interview.srt"),str(root/"keep.json"),
                "--insert-ms","5000","--require-insert","--summary","--envelope"]),1)
        result = json.loads(out.getvalue())
        self.assertEqual((result["exit_code"],result["data"]["exit_code"]),(1,1))
        self.assertFalse(result["data"]["insert_slots"]["passed"])

    def test_reserved_overlap(self):
        from cueseam import exclude_output
        spans = [(11,13),(3,7),(6,8)]
        for length in range(1,10):
            slots = dict(starts_ms=[[0,5],[7,15]],duration_ms=length)
            out = exclude_output(slots,spans)
            starts = [t for a,b in out["starts_ms"] for t in range(a,b+1)]
            self.assertEqual(starts,[t for t in range(16) if t!=6 and
                                     all(t+length<=a or t>=b for a,b in spans)])

    def test_reservation_impact(self):
        from cueseam import exclude_output
        base = dict(duration_ms=4,starts_ms=[[0,4],[8,20]])
        result = exclude_output(base,[(5,8),(6,11),(19,22)])
        self.assertEqual(result["reservation_impact"],dict(starts_ms=[[2,4],[8,10],[16,20]],choices=11))
        self.assertEqual(result["choices"],7)

    def test_slack_around_reserved_time(self):
        from cueseam import require_slack, exclude_output
        base = dict(starts_ms=[[0,20]],duration_ms=2)
        slots = exclude_output(base,[(8,11)])
        self.assertEqual(require_slack(slots,3)["starts_ms"],[[3,3],[14,17]])
        self.assertEqual(require_slack(slots,5)["empty_reason"],"insufficient_slack")

    def test_pack_titles(self):
        from cueseam import pack_titles
        from itertools import combinations
        starts = [0,1,2,4,5,8,9,10]
        for gap in range(5):
            out = pack_titles(dict(duration_ms=3,starts_ms=[[0,2],[4,5],[8,10]]),gap)
            optimum = max(n for n in range(len(starts)+1) for row in combinations(starts,n)
                          if all(y-x>=3+gap for x,y in zip(row,row[1:])))
            self.assertEqual(out["count"],optimum)
        self.assertEqual(pack_titles(dict(duration_ms=1,starts_ms=[[0,10**10]]),0)["count"],10**10+1)

    def test_frame_pack(self):
        from cueseam import pack_titles
        plan = pack_titles(dict(duration_ms=34,starts_ms=[[1,33],[34,300],[301,400]]),0,"30000/1001")
        self.assertEqual(plan["stride_frames"],2)
        ids = [r["start_frame"]+2*i for r in plan["runs"] for i in range(r["count"])]
        self.assertEqual(ids,[2,4,6,8,10])
        self.assertEqual(pack_titles(dict(duration_ms=10,starts_ms=[[1,9]]),0,25)["count"],0)

    def test_title_capacity_gate(self):
        import io, contextlib, json, cueseam
        from pathlib import Path
        root = Path(__file__).parent / "examples"
        with contextlib.redirect_stdout(io.StringIO()) as out:
            code = cueseam.main([str(root/"interview.srt"),str(root/"keep.json"),
                "--insert-ms","200","--pack-gap-ms","50","--insert-fps","25","--require-titles","100"])
        self.assertEqual(code,1)
        plan = json.loads(out.getvalue())["insert_slots"]["packing"]
        self.assertEqual(plan["count"]+plan["shortfall"],100)
        self.assertEqual(plan["stride_frames"],7)

    def test_packed_page(self):
        from cueseam import packed_entries,pack_titles
        plan = pack_titles(dict(duration_ms=40, starts_ms=[[0,40],[120,240]]),0,25)
        self.assertEqual(packed_entries(plan,1,2),dict(offset=1,next_offset=3,entries=[
            dict(number=2,start_frame=1),dict(number=3,start_frame=3)]))
        huge = pack_titles(dict(duration_ms=1,starts_ms=[[0,10**12]]),0)
        self.assertEqual(packed_entries(huge,10**12,2)["entries"],[dict(number=10**12+1,start_ms=10**12)])
        with self.assertRaises(ValueError):
            packed_entries(huge,0,1001)

    def test_pack_pages_against_expansion(self):
        from cueseam import packed_entries, pack_titles
        for rate in (None,25,"30000/1001"):
            plan = pack_titles(dict(duration_ms=27, starts_ms=[[2,11],[41,100],[200,401],[510,890]]),4,rate)
            field = "start_frame" if rate else "start_ms"
            step = plan["stride_frames" if rate else "stride_ms"]
            expanded = [r[field]+j*step for r in plan["runs"] for j in range(r["count"])]
            for offset in range(len(expanded)+2):
                page = packed_entries(plan,offset,3)
                self.assertEqual([i[field] for i in page["entries"]],expanded[offset:offset+3])
                self.assertEqual(page["next_offset"],offset+3 if offset+3<len(expanded) else None)

    def test_ntsc_ends(self):
        from cueseam import packed_entries,pack_titles
        plan = pack_titles(dict(duration_ms=1001,starts_ms=[[0,2002]]),0,"30000/1001")
        rows = packed_entries(plan,0,3,duration_ms=1001)["entries"]
        self.assertEqual([(r["start_frame"],r["end_exclusive_frame"]) for r in rows],
                         [(0,30),(30,60),(60,90)])

    def test_whole_frame_fit(self):
        from cueseam import pack_titles
        slots = dict(duration_ms=21,starts_ms=[[0,18],[40,59],[80,179]])
        p = pack_titles(slots,1,25,whole_frames=True)
        self.assertEqual(p["stride_frames"],2)
        self.assertEqual(p["runs"],[dict(start_frame=1,count=1),dict(start_frame=3,count=1)])
        self.assertEqual(pack_titles(dict(duration_ms=1001,starts_ms=[[0,0]]),0,
            "30000/1001",whole_frames=True)["count"],1)

    def test_capacity_attribution(self):
        import io, contextlib, json, cueseam
        from pathlib import Path
        root = Path(__file__).parent / "examples"
        with contextlib.redirect_stdout(io.StringIO()) as out:
            cueseam.main([str(root/"interview.srt"),str(root/"keep.json"),
                "--insert-ms","21","--pack-gap-ms","1","--insert-fps","25","--whole-frames"])
        plan = json.loads(out.getvalue())["insert_slots"]["packing"]
        cap = plan["capacity"]
        self.assertGreater(cap["rounded_tail_and_gap_loss"],0)
        self.assertEqual(cap["millisecond"],plan["count"]+cap["alignment_loss"]+cap["rounded_tail_and_gap_loss"])

    def test_maximum_feasible_gap(self):
        from cueseam import feasible_gap, pack_titles
        slots = dict(duration_ms=40,starts_ms=[[0,120],[180,301]])
        for fps,whole in [(None,False),(25,True),("30000/1001",False)]:
            for target in (3,4,9):
                candidates = [i for i in range(101) if pack_titles(slots,i,fps,whole_frames=whole)["count"]>=target]
                self.assertEqual(feasible_gap(slots,100,target,fps,whole),max(candidates,default=None))

    def test_feasible_length(self):
        from cueseam import feasible_length, insert_slots,pack_titles
        def build(d):
            return insert_slots([],210,d,cuts=[97])
        for rate,strict in [(None,False),(25,True),("30000/1001",False)]:
            for n in [2,5,500]:
                brute = [x for x in range(1,161) if pack_titles(build(x),8,rate,whole_frames=strict)["count"] >= n]
                self.assertEqual(feasible_length(build,160,8,n,rate,strict),max(brute,default=None))

    def test_alternative_page(self):
        import io, contextlib, json, cueseam
        from pathlib import Path
        root = Path(__file__).parent / "examples"
        with contextlib.redirect_stdout(io.StringIO()) as out:
            code = cueseam.main([str(root/"interview.srt"),str(root/"keep.json"),"--insert-ms","10",
                "--pack-gap-ms","1000000","--require-titles","2","--pack-page","0","2","--pack-ends"])
        plan = json.loads(out.getvalue())["insert_slots"]["packing"]
        self.assertEqual(code,1)
        self.assertEqual(plan["count"],1)
        rows = plan["alternatives"]["gap"]["page"]["entries"]
        self.assertEqual(len(rows),2)
        self.assertEqual(rows[1]["end_exclusive_ms"]-rows[1]["start_ms"],10)

    def test_quota_constraint(self):
        from cueseam import quota_cause
        s = dict(starts_ms=[[0,79]],duration_ms=21)
        self.assertEqual(quota_cause(s,0,5,25,True),"insufficient_space")
        self.assertEqual(quota_cause(s,59,2,25,True),"gap")
        self.assertEqual(quota_cause(s,0,3,25,True),"frame_alignment")
        self.assertEqual(quota_cause(s,1,2,25,True),"frame_rounding")
        self.assertIsNone(quota_cause(s,0,2,25,True))

    def test_title_character_budget(self):
        import io,contextlib,json,cueseam
        from pathlib import Path
        root = Path(__file__).parent / "examples"
        with contextlib.redirect_stdout(io.StringIO()) as out:
            cueseam.main([str(root/"interview.srt"),str(root/"keep.json"),"--insert-ms","199",
                "--pack-gap-ms","0","--max-cps","20","--insert-fps","25"])
        self.assertEqual(json.loads(out.getvalue())["insert_slots"]["packing"]["max_title_chars"],3)
        self.assertEqual(cueseam.title_budget(200,20),4)

    def test_title_fit(self):
        from cueseam import title_fit
        self.assertEqual(title_fit("İ\r\nxy",199,15),dict(characters=3,minimum_ms=200,extra_ms=1,fits=False))
        self.assertTrue(title_fit("x",67,15)["fits"])

    def test_shortening_conflicts_with_readability(self):
        import io,contextlib,json,cueseam
        from pathlib import Path
        root = Path(__file__).parent / "examples"
        with contextlib.redirect_stdout(io.StringIO()) as output:
            cueseam.main([str(root/"interview.srt"),str(root/"keep.json"),"--insert-ms","1000",
                "--pack-gap-ms","0","--require-titles","20","--longest-insert",
                "--max-cps","10","--title-text","0123456789"])
        plan=json.loads(output.getvalue())["insert_slots"]["packing"]
        self.assertTrue(plan["title_fit"]["fits"])
        self.assertFalse(plan["shortened_title_fit"]["fits"])
        self.assertEqual(plan["shortened_title_fit"]["extra_ms"],1000-plan["suggested_duration_ms"])

    def test_joint_readable_proposal(self):
        from cueseam import readable_plan,insert_slots
        build = lambda n: insert_slots([],1000,n)
        self.assertEqual(readable_plan(build,300,200,3),dict(duration_ms=300,gap_ms=50,count=3))
        self.assertIsNone(readable_plan(build,334,200,3))
        self.assertEqual(readable_plan(build,300,200,3,25,True)["gap_ms"],0)

    def test_readable_gate(self):
        import io,contextlib,json,cueseam
        from pathlib import Path
        root = Path(__file__).parent / "examples"
        for length in [99,100]:
            with contextlib.redirect_stdout(io.StringIO()) as output:
                code=cueseam.main([str(root/"interview.srt"),str(root/"keep.json"),"--insert-ms",str(length),
                    "--pack-gap-ms","0","--max-cps","100","--title-text","0123456789","--require-readable"])
            self.assertEqual(code,int(length<100))
            self.assertEqual(json.loads(output.getvalue())["insert_slots"]["packing"]["readable_passed"],length==100)

    def test_multiline_layout(self):
        from cueseam import title_layout
        text="a\r\nbcd\nİ"
        self.assertEqual(title_layout(text,3,2),dict(lines=3,columns=3,wide_lines=[2],fits=False))
        self.assertTrue(title_layout(text,3,3)["fits"])
        self.assertFalse(title_layout(text,2,None)["fits"])

    def test_balanced_break(self):
        from cueseam import title_layout
        self.assertEqual(title_layout("a bb cc d",2,7)["suggested_break"],dict(offset=4,widths=[4,4]))
        self.assertIsNone(title_layout("longword a",2,5)["suggested_break"])
        self.assertIsNone(title_layout("a bbb",2,3)["suggested_break"])
        self.assertNotIn("suggested_break",title_layout("aa bb",1,3))

    def test_break_preview(self):
        from cueseam import title_layout,break_preview,title_fit
        text="a bb cc d"
        self.assertFalse(title_fit(text,800,10)["fits"])
        preview=break_preview(text,title_layout(text,2,5),800,10)
        self.assertTrue(preview["fits"])
        self.assertEqual(preview["characters"],8)
        self.assertIsNone(break_preview(text,title_layout(text,1,5),800,10))

    def test_line_reading_exact_offsets(self):
        from cueseam import line_reading
        rows=line_reading("x\r\ny\n\nz",3)
        self.assertEqual([r["through_ms"] for r in rows],[334,667,667,1000])
        self.assertEqual(rows[2]["characters"],0)

    def test_reading_cutoff(self):
        from cueseam import reading_cutoff,line_reading
        lines=line_reading("ab\r\n\ncde",5)
        self.assertEqual(reading_cutoff(lines,600,5),dict(line=3,column=2))
        self.assertEqual(reading_cutoff(lines,399,5),dict(line=1,column=2))
        self.assertIsNone(reading_cutoff(lines,1000,5))

    def test_complete_words_in_budget(self):
        from cueseam import readable_words
        self.assertEqual(readable_words("bir iki\r\nüç",600,10),dict(total=3,complete=1,remaining=2,words_per_minute=300))
        self.assertEqual(readable_words("bir iki\r\nüç",700,10)["complete"],2)
        self.assertEqual(readable_words("bir iki\r\nüç",900,10)["complete"],3)

    def test_word_gate(self):
        import io,contextlib,json,cueseam
        from pathlib import Path
        root=Path(__file__).parent/"examples"
        for speed in [119,120]:
            with contextlib.redirect_stdout(io.StringIO()) as out:
                cueseam.main([str(root/"interview.srt"),str(root/"keep.json"),"--insert-ms","500",
                    "--pack-gap-ms","0","--max-cps","100","--title-text","x","--title-wpm",str(speed),"--require-readable"])
            p=json.loads(out.getvalue())["insert_slots"]["packing"]
            self.assertEqual(p["word_budget"]["fits"],speed==120)
            self.assertEqual(p["readable_passed"],speed==120)

    def test_shorten_word_limit(self):
        import io,contextlib,json,cueseam
        from pathlib import Path
        root=Path(__file__).parent/"examples"
        with contextlib.redirect_stdout(io.StringIO()) as output:
            cueseam.main([str(root/"interview.srt"),str(root/"keep.json"),"--insert-ms","1000",
                "--pack-gap-ms","0","--require-titles","20","--longest-insert","--title-text","a b",
                "--max-cps","100","--title-wpm","120"])
        p=json.loads(output.getvalue())["insert_slots"]["packing"]
        self.assertTrue(p["word_budget"]["fits"])
        self.assertFalse(p["shortened_word_budget"]["fits"])
        self.assertEqual(p["shortened_word_budget"]["minimum_ms"],1000)

    def test_layout_aware_option(self):
        from cueseam import title_layout,title_fit,break_preview,readable_option,insert_slots
        build=lambda n: insert_slots([],2000,n)
        layout=title_layout("abc def",2,4)
        plan=dict(title_layout=layout,title_fit=title_fit("abc def",500,10),word_budget={"minimum_ms":700})
        self.assertIsNone(readable_option(build,plan,0,2))
        plan["break_preview"]=break_preview("abc def",layout,500,10)
        self.assertEqual(readable_option(build,plan,0,2),dict(duration_ms=700,count=2,gap_ms=0,break_offset=3,break_widths=[3,3]))

    def test_readable_option_missing_break(self):
        from cueseam import title_layout,title_fit,readable_option,insert_slots
        plan=dict(title_layout=title_layout("toolong",2,2),title_fit=title_fit("toolong",500,10),
                  word_budget={},break_preview=None)
        self.assertIsNone(readable_option(lambda n: insert_slots([],2000,n),plan,0,1))

    def test_unicode_line_boundary_reading_consistency(self):
        from cueseam import title_fit,line_reading,reading_cutoff,readable_words
        for sep in ("\u0085","\u2028","\u2029","\r","\r\n","\v"):
            title="ab"+sep+"cd"
            fit=title_fit(title,400,10)
            self.assertEqual(fit["characters"],4)
            self.assertEqual(fit["minimum_ms"],line_reading(title,10)[-1]["through_ms"])
            self.assertIsNone(reading_cutoff(line_reading(title,10),400,10))
            self.assertEqual(readable_words(title,400,10)["complete"],2)

    def test_break_multiple_ordinary_spaces(self):
        from cueseam import title_layout,break_preview,readable_option,title_fit,insert_slots
        text="abc   def"
        layout=title_layout(text,2,3)
        self.assertEqual(layout["suggested_break"],dict(offset=3,widths=[3,3],replace_length=3))
        preview=break_preview(text,layout,600,10)
        self.assertTrue(preview["fits"])
        plan=dict(title_layout=layout,break_preview=preview,title_fit=title_fit(text,600,10),word_budget={})
        choice=readable_option(lambda n: insert_slots([],1200,n),plan,0,2)
        self.assertEqual((choice["duration_ms"],choice["count"],choice["break_replace_length"]),(600,2,3))
        self.assertIsNone(title_layout("abc \u00a0 def",2,3)["suggested_break"])

    def test_three_line_wrap_and_reading_quota(self):
        from cueseam import title_layout,break_preview,title_fit,readable_option,insert_slots
        title="abc  def ghi"
        layout=title_layout(title,3,3)
        self.assertEqual(layout["suggested_wrap"],dict(breaks=[dict(offset=3,replace_length=2),dict(offset=8,replace_length=1)],widths=[3,3,3]))
        self.assertNotIn("suggested_wrap",title_layout(title,2,3))
        preview=break_preview(title,layout,900,10)
        self.assertEqual(preview["minimum_ms"],900)
        plan=dict(title_layout=layout,break_preview=preview,title_fit=title_fit(title,900,10),word_budget={})
        choice=readable_option(lambda n:insert_slots([],1800,n),plan,0,2)
        self.assertEqual((choice["count"],choice["wrap_widths"]),(2,[3,3,3]))
        self.assertNotIn("suggested_wrap",title_layout("abc too-long ghi",3,3))

    def test_wrap_existing_lines_preserves_crlf_offsets(self):
        from cueseam import title_layout,break_preview
        text="ok\r\nabc def ghi\u2028end"
        layout=title_layout(text,5,3)
        self.assertEqual(layout["suggested_wrap"],dict(breaks=[dict(offset=7,replace_length=1),dict(offset=11,replace_length=1)],widths=[2,3,3,3,3]))
        self.assertEqual(break_preview(text,layout,1400,10)["characters"],14)
        self.assertNotIn("suggested_wrap",title_layout(text,4,3))
        self.assertNotIn("suggested_wrap",title_layout("ok\nlongword",5,3))

    def test_minimum_columns_respects_original_line_count(self):
        from cueseam import minimum_title_columns,title_layout
        for text,lines,expected in [("abc def ghi",2,7),("abc def ghi",3,3),("ok\r\nlongword",2,8),("a\nb",1,None)]:
            self.assertEqual(minimum_title_columns(text,lines),expected)
            if expected is not None:
                result=title_layout(text,lines,expected)
                self.assertTrue(result["fits"] or result.get("suggested_break") or result.get("suggested_wrap"))
                less=title_layout(text,lines,expected-1)
                self.assertFalse(less["fits"] or less.get("suggested_break") or less.get("suggested_wrap"))
