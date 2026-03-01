from nicegui import ui
import polars as pl

example_election = pl.read_csv("election/example.csv")

global ballot 
ballot = example_election.select(["Name", "Author"])

vote_choices = ["Love", "Yes", "Veto"]
for col in vote_choices:
    ballot = ballot.with_columns(pl.lit(0).alias(col))


ui.label("Vote")
table = ui.table.from_polars(example_election)

ui.add_css('''
    .vote-love { background-color: #8cb369; }
    .vote-yes  { background-color: #f9c74f; }
    .vote-veto { background-color: #bc4b51; }
''')

def add_vote(args):
    name = args[0]
    author = args[1]
    vote = args[2]

    global ballot

    for option in vote_choices:
        ballot = ballot.with_columns(
            pl.when((pl.col("Name") == name) & (pl.col("Author") == author))
            .then(0)
            .otherwise(pl.col(option))
            .alias(option)
        )

    ballot = ballot.with_columns(
        pl.when((pl.col("Name") == name) & (pl.col("Author") == author))
        .then(pl.col(vote) + 1)
        .otherwise(pl.col(vote))
        .alias(vote)
    )
    print(ballot)
    return ballot

thing = 0

def merge_votes(prelim):
    # check that ballot has been filled in
    # join, add _ballot to love, yes, veto columns
    # do an addition
    # write back
    global ballot
    merged = prelim.join(ballot, on = ["Name", "Author"], suffix = "_ballot")
    for option in vote_choices:
        merged = merged.with_columns(
            pl.col(option).add(pl.col(f"{option}_ballot"))
        ).drop([f"{option}_ballot"])

    return merged

def process_vote(filename, user):
    global ballot
    ballot.write_csv(f"election/{filename}_{user}.csv")
    prelim = pl.read_csv(f"election/{filename}.csv")
    updated = merge_votes(prelim)
    updated.write_csv(f"election/{filename}_{user}.csv")

def add_voting_button(table, column, css_class):
    with table.add_slot(f'body-cell-{column}'):
        with table.cell('action'):
            ui.button(column).props('flat').on(
                'click',
                js_handler=f'''(event) => {{
                    const row = event.target.closest('tr');
                    if (row) {{
                        row.classList.remove('vote-love');
                        row.classList.remove('vote-yes');
                        row.classList.remove('vote-veto');
                        row.classList.add('{css_class}');
                    }}
                    console.log(event)
                    emit(props.row.Name, props.row.Author, props.col.name);
                }}''',
                handler = lambda e: add_vote(e.args), # TODO: add vote to example_election
            )

    return ui

ui = add_voting_button(table, "Love", 'vote-love')
ui = add_voting_button(table, "Yes", 'vote-yes')
ui = add_voting_button(table, "Veto", 'vote-veto')

with ui.row():
    ui.input(label='Name', placeholder="Name")
    ui.button("Submit")

ui.label("Results")
results_table = ui.table.from_polars(example_election)


ui.run()