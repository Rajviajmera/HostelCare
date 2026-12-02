
from flask import (
    Blueprint,
    render_template,
    redirect,
    url_for,
    flash,
    session,
    request
)

from app.forms import (
    ExpenseForm,
    RegisterForm,
    LoginForm,
    GroupForm,
    MemberForm,
    AddGroupMemberForm,
    ComplaintForm
)

from flask_login import (
    login_required,
    current_user,
    login_user,
    logout_user
)

from app.models import (
    User,
    Group,
    GroupMember,
    Expense,
    Member,
    Complaint
)

# Used to combine multiple conditions in database queries.
from sqlalchemy import or_, and_

from app import db


# Creates a Blueprint to organize the main application routes.
main = Blueprint(
    "main",
    __name__
)


# --------------------------------------------------
# HOME PAGE
# --------------------------------------------------

@main.route("/")
def home():
    # Redirects the user to the login page.
    return redirect(
        url_for("main.login")
    )


# --------------------------------------------------
# USER REGISTRATION
# --------------------------------------------------

@main.route(
    "/register",
    methods=["GET", "POST"]
)
def register():
    # Creates an empty registration form.
    form = RegisterForm()

    # Checks whether the submitted form is valid.
    if form.validate_on_submit():

        # Checks whether the email is already registered.
        existing_user = User.query.filter_by(
            email=form.email.data
        ).first()

        if existing_user:

            # Shows an error message if the email exists.
            flash(
                "Email already registered."
            )

            # Sends the user to the login page.
            return redirect(
                url_for("main.login")
            )

        # Creates a new user with the entered details.
        user = User(
            username=form.username.data,
            email=form.email.data
        )

        # Saves the password in hashed form.
        user.set_password(
            form.password.data
        )

        # Adds the new user to the database.
        db.session.add(user)

        # Saves the registration details.
        db.session.commit()

        flash(
            "Registration successful."
        )

        # Redirects the user to the login page.
        return redirect(
            url_for("main.login")
        )

    # Displays the registration page.
    return render_template(
        "register.html",
        form=form
    )


# --------------------------------------------------
# USER LOGIN
# --------------------------------------------------

@main.route(
    "/login",
    methods=["GET", "POST"]
)
def login():
    # Creates the login form.
    form = LoginForm()

    # Checks whether the login form is valid.
    if form.validate_on_submit():

        # Finds the user with the entered email.
        user = User.query.filter_by(
            email=form.email.data
        ).first()

        # Checks whether the user exists and
        # the entered password is correct.
        if user and user.check_password(
            form.password.data
        ):

            # Logs the user into the application.
            login_user(user)

            # Opens the dashboard after login.
            return redirect(
                url_for(
                    "main.dashboard"
                )
            )

        # Displays an error for incorrect credentials.
        flash(
            "Invalid Credentials"
        )

    # Displays the login page.
    return render_template(
        "login.html",
        form=form
    )


# --------------------------------------------------
# USER DASHBOARD
# --------------------------------------------------

@main.route("/dashboard")
@login_required
def dashboard():
    # Displays the dashboard of the logged-in user.
    # current_user contains the currently logged-in user.
    return render_template(
        "dashboard.html",
        user=current_user
    )


# --------------------------------------------------
# USER LOGOUT
# --------------------------------------------------

@main.route("/logout")
@login_required
def logout():
    # Logs the user out of the application.
    logout_user()

    # Redirects the user to the login page.
    return redirect(
        url_for("main.login")
    )


# --------------------------------------------------
# ADD PERSONAL EXPENSE
# --------------------------------------------------

@main.route(
    "/add-expense",
    methods=["GET", "POST"]
)
@login_required
def add_expense():
    # Creates the expense form.
    form = ExpenseForm()

    # Checks whether the expense form is valid.
    if form.validate_on_submit():

        # Creates a new personal expense.
        expense = Expense(
            title=form.title.data,
            amount=form.amount.data,
            category=form.category.data,

            # Stores the user who paid the expense.
            paid_by=current_user.id,

            # Connects the expense to the logged-in user.
            user_id=current_user.id
        )

        # Adds the expense to the database.
        db.session.add(expense)

        # Saves the expense.
        db.session.commit()

        flash(
            "Expense added successfully!",
            "success"
        )

        # Redirects to the expense list.
        return redirect(
            url_for("main.expenses")
        )

    # Displays the add expense page.
    return render_template(
        "add_expense.html",
        form=form
    )


# --------------------------------------------------
# VIEW PERSONAL EXPENSES
# --------------------------------------------------

@main.route("/expenses")
@login_required
def expenses():

    # Gets expenses belonging to the logged-in user.
    # Displays the newest expenses first.
    all_expenses = Expense.query.filter_by(
        user_id=current_user.id
    ).order_by(
        Expense.created_at.desc()
    ).all()

    # Sends the expenses to the HTML page.
    return render_template(
        "expenses.html",
        expenses=all_expenses
    )


# --------------------------------------------------
# DELETE PERSONAL EXPENSE
# --------------------------------------------------

@main.route(
    "/delete-expense/<int:expense_id>",
    methods=["POST"]
)
def delete_expense(expense_id):

    # Checks whether the user is logged in.
    if "user_id" not in session:

        return redirect(
            url_for("main.login")
        )

    # Finds the expense using its ID.
    # Returns a 404 error if it does not exist.
    expense = Expense.query.get_or_404(
        expense_id
    )

    # Checks whether the expense belongs to the user.
    if expense.user_id != current_user.id:

        flash(
            "You cannot delete this expense."
        )

        return redirect(
            url_for("main.expenses")
        )

    # Deletes the selected expense.
    db.session.delete(expense)

    # Saves the deletion in the database.
    db.session.commit()

    flash(
        "Expense deleted successfully."
    )

    # Returns to the expense list.
    return redirect(
        url_for("main.expenses")
    )


# --------------------------------------------------
# VIEW USER GROUPS
# --------------------------------------------------

@main.route(
    "/groups",
    methods=["GET", "POST"]
)
@main.route("/groups")
@login_required
def groups():

    # Finds groups in which the current user is a member.
    # JOIN connects the Group and GroupMember tables.
    user_groups = Group.query.join(
        GroupMember,
        Group.id == GroupMember.group_id
    ).filter(
        GroupMember.user_id == current_user.id
    ).all()

    # Displays the groups list.
    return render_template(
        "groups.html",
        groups=user_groups
    )


# --------------------------------------------------
# CREATE A GROUP
# --------------------------------------------------

@main.route(
    "/groups/create",
    methods=["GET", "POST"]
)
@login_required
def create_group():

    # Creates the group creation form.
    form = GroupForm()

    # Checks whether the submitted form is valid.
    if form.validate_on_submit():

        # Creates a new group.
        group = Group(
            name=form.name.data,
            user_id=current_user.id
        )

        # Adds the group to the database.
        db.session.add(group)

        # Saves the group temporarily to generate its ID.
        db.session.flush()

        # Adds the group creator as its first member.
        membership = GroupMember(
            group_id=group.id,
            user_id=current_user.id
        )

        # Saves the membership record.
        db.session.add(membership)

        # Saves the group and membership together.
        db.session.commit()

        flash(
            "Group created successfully!",
            "success"
        )

        # Redirects to the groups page.
        return redirect(
            url_for("main.groups")
        )

    # Displays the create group page.
    return render_template(
        "create_group.html",
        form=form
    )


# --------------------------------------------------
# VIEW GROUP DETAILS
# --------------------------------------------------

@main.route(
    "/group/<int:group_id>"
)
@login_required
def group(group_id):

    # Finds the group using its ID.
    group = Group.query.get_or_404(
        group_id
    )

    # Checks whether the current user belongs to this group.
    membership = GroupMember.query.filter_by(
        group_id=group_id,
        user_id=current_user.id
    ).first()

    # Prevents non-members from viewing group details.
    if not membership:

        flash(
            "You are not a member of this group.",
            "danger"
        )

        return redirect(
            url_for("main.groups")
        )

    # Gets all membership records for this group.
    memberships = GroupMember.query.filter_by(
        group_id=group_id
    ).all()

    # Creates an empty list to store group members.
    members = []

    # Finds the user details for each membership.
    for item in memberships:

        user = User.query.get(item.user_id)

        # Adds the user to the members list.
        if user:
            members.append(user)

    # Creates the form used to add group members.
    form = AddGroupMemberForm()

    # Displays the group details and member list.
    return render_template(
        "group.html",
        group=group,
        members=members,
        form=form
    )


# --------------------------------------------------
# ADD GROUP EXPENSE
# --------------------------------------------------

@main.route(
    "/group/<int:user_id>/add-expense",
    methods=["GET", "POST"]
)
@login_required
def add_group_expense(user_id):

    # Checks whether the user is logged in.
    if "user_id" not in session:

        return redirect(
            url_for("main.login")
        )

    # Finds the group using the given ID.
    group = Group.query.get_or_404(
        user_id
    )

    # Runs when the expense form is submitted.
    if request.method == "POST":

        # Gets the expense title from the form.
        title = request.form.get(
            "title"
        )

        # Gets the expense amount from the form.
        amount = request.form.get(
            "amount"
        )

        # Gets the person who paid the expense.
        paid_by = request.form.get(
            "paid_by"
        )

        # Creates a new group expense.
        expense = Expense(
            title=title,

            # Converts the amount into a number.
            amount=float(amount),

            paid_by=paid_by,

            # Connects the expense to the group.
            group_id=group.id
        )

        # Adds the expense to the database.
        db.session.add(expense)

        # Saves the group expense.
        db.session.commit()

        # Redirects to the group expense list.
        return redirect(
            url_for(
                "main.group_expenses",
                user_id=group.id
            )
        )

    # Displays the add group expense page.
    return render_template(
        "add_group_expense.html",
        group=group
    )


# --------------------------------------------------
# DELETE GROUP EXPENSE
# --------------------------------------------------

@main.route(
    "/delete-group-expense/<int:expense_id>",
    methods=["POST"]
)
def delete_group_expense(expense_id):

    # Checks whether the user is logged in.
    if "user_id" not in session:

        return redirect(
            url_for("main.login")
        )

    # Finds the selected expense.
    expense = Expense.query.get_or_404(
        expense_id
    )

    # Finds the group connected to the expense.
    group = Group.query.get_or_404(
        expense.group_id
    )

    # Checks whether the current user created the group.
    if group.user_id != session["user_id"]:

        flash(
            "You cannot delete this expense."
        )

        return redirect(
            url_for(
                "main.group_expenses",
                group_id=group.id
            )
        )

    # Deletes the group expense.
    db.session.delete(expense)

    # Saves the deletion.
    db.session.commit()

    # Redirects to the group expense list.
    return redirect(
        url_for(
            "main.group_expenses",
            group_id=group.id
        )
    )


# --------------------------------------------------
# ADD AND VIEW HOSTEL MEMBERS
# --------------------------------------------------

@main.route(
    "/members",
    methods=["GET", "POST"]
)
@login_required
def members():

    # Creates the hostel member form.
    form = MemberForm()

    # Checks whether the submitted form is valid.
    if form.validate_on_submit():

        # Creates a new hostel member.
        member = Member(
            name=form.name.data,
            room_no=form.room_no.data,

            # Connects the member to the current user.
            user_id=current_user.id
        )

        # Adds the member to the database.
        db.session.add(member)

        # Saves the member details.
        db.session.commit()

        flash(
            "Hostel member added successfully!",
            "success"
        )

        # Redirects to the members page.
        return redirect(
            url_for("main.members")
        )

    # Gets hostel members belonging to the current user.
    member_list = Member.query.filter_by(
        user_id=current_user.id
    ).all()

    # Displays the member form and member list.
    return render_template(
        "members.html",
        form=form,
        members=member_list
    )


# --------------------------------------------------
# ADD A USER TO A GROUP
# --------------------------------------------------

@main.route(
    "/group/<int:group_id>/add-member",
    methods=["POST"]
)
@login_required
def add_group_member(group_id):

    # Finds the selected group.
    group = Group.query.get_or_404(
        group_id
    )

    # Checks whether the current user belongs to the group.
    membership = GroupMember.query.filter_by(
        group_id=group_id,
        user_id=current_user.id
    ).first()

    # Only existing group members can add new members.
    if not membership:

        flash(
            "You are not a member of this group.",
            "danger"
        )

        return redirect(
            url_for("main.groups")
        )

    # Gets the username entered in the form.
    username = request.form.get(
        "username"
    )

    # Finds the user with the entered username.
    user = User.query.filter_by(
        username=username
    ).first()

    # Checks whether the username exists.
    if not user:

        flash(
            "User not found.",
            "danger"
        )

        return redirect(
            url_for(
                "main.group",
                group_id=group_id
            )
        )

    # Checks whether the user is already a member.
    already_member = GroupMember.query.filter_by(
        group_id=group_id,
        user_id=user.id
    ).first()

    if already_member:

        flash(
            "User is already a group member.",
            "warning"
        )

        return redirect(
            url_for(
                "main.group",
                group_id=group_id
            )
        )

    # Creates a new group membership.
    new_member = GroupMember(
        group_id=group_id,
        user_id=user.id
    )

    # Adds the membership to the database.
    db.session.add(new_member)

    # Saves the new membership.
    db.session.commit()

    flash(
        "User added to group.",
        "success"
    )

    # Returns to the group details page.
    return redirect(
        url_for(
            "main.group",
            group_id=group_id
        )
    )


# --------------------------------------------------
# SUBMIT A NEW COMPLAINT
# --------------------------------------------------

@main.route(
    "/complaint/new",
    methods=["GET", "POST"]
)
@login_required
def new_complaint():

    # Creates the complaint form.
    form = ComplaintForm()

    # Checks whether the complaint form is valid.
    if form.validate_on_submit():

        # Creates a new complaint.
        complaint = Complaint(
            title=form.title.data,
            description=form.description.data,
            category=form.category.data,

            # Sets the initial complaint status.
            status="Pending",

            # Makes the complaint visible only to admin.
            visibility="admin",

            # Stores the user who submitted the complaint.
            created_by=current_user.id
        )

        # Adds the complaint to the database.
        db.session.add(complaint)

        # Saves the complaint.
        db.session.commit()

        flash(
            "Complaint submitted successfully!",
            "success"
        )

        # Redirects to the user's complaints page.
        return redirect(
            url_for("main.my_complaints")
        )

    # Displays the new complaint page.
    return render_template(
        "new_complaint.html",
        form=form
    )


# --------------------------------------------------
# VIEW MY COMPLAINTS
# --------------------------------------------------

@main.route("/my-complaints")
@login_required
def my_complaints():

    # Gets complaints that the current user can see:
    # 1. Complaints created by the current user.
    # 2. Complaints visible to everyone.
    # 3. Complaints specifically shared with the user.
    complaints = Complaint.query.filter(
        or_(
            Complaint.created_by == current_user.id,

            Complaint.visibility == "everyone",

            and_(
                Complaint.visibility == "specific",
                Complaint.target_user_id ==
                current_user.id
            )
        )
    ).order_by(
        Complaint.created_at.desc()
    ).all()

    # Displays the complaints list.
    return render_template(
        "my_complaints.html",
        complaints=complaints
    )


# --------------------------------------------------
# ADMIN VIEW ALL COMPLAINTS
# --------------------------------------------------

@main.route("/admin/complaints")
@login_required
def admin_complaints():

    # Checks whether the current user is an admin.
    if not current_user.is_admin:

        flash(
            "Admin access required.",
            "danger"
        )

        return redirect(
            url_for("main.dashboard")
        )

    # Gets all complaints, newest first.
    complaints = Complaint.query.order_by(
        Complaint.created_at.desc()
    ).all()

    # Gets all users for the specific visibility option.
    users = User.query.order_by(
        User.username
    ).all()

    # Displays the admin complaints page.
    return render_template(
        "admin_complaints.html",
        complaints=complaints,
        users=users
    )


# --------------------------------------------------
# ADMIN UPDATE COMPLAINT
# --------------------------------------------------

@main.route(
    "/admin/complaint/<int:complaint_id>/update",
    methods=["POST"]
)
@login_required
def update_complaint(complaint_id):

    # Checks whether the current user is an admin.
    if not current_user.is_admin:

        flash(
            "Admin access required.",
            "danger"
        )

        return redirect(
            url_for("main.dashboard")
        )

    # Finds the complaint using its ID.
    complaint = Complaint.query.get_or_404(
        complaint_id
    )

    # Gets the new status from the submitted form.
    status = request.form.get(
        "status"
    )

    # Gets the new visibility option from the form.
    visibility = request.form.get(
        "visibility"
    )

    # Allows only these complaint statuses.
    if status not in [
        "Pending",
        "Clear",
        "Unclear"
    ]:

        flash(
            "Invalid complaint status.",
            "danger"
        )

        return redirect(
            url_for("main.admin_complaints")
        )

    # Allows only these complaint visibility options.
    if visibility not in [
        "admin",
        "everyone",
        "specific"
    ]:

        flash(
            "Invalid complaint visibility.",
            "danger"
        )

        return redirect(
            url_for("main.admin_complaints")
        )

    # Updates the complaint status.
    complaint.status = status

    # Updates the complaint visibility.
    complaint.visibility = visibility

    # If the complaint is shared with a specific user,
    # get and validate that user's ID.
    if visibility == "specific":

        target_user_id = request.form.get(
            "target_user_id"
        )

        # Checks whether a user was selected.
        if not target_user_id:

            flash(
                "Please select a user.",
                "danger"
            )

            return redirect(
                url_for("main.admin_complaints")
            )

        # Finds the selected user in the database.
        target_user = User.query.get(
            int(target_user_id)
        )

        # Checks whether the selected user exists.
        if not target_user:

            flash(
                "Selected user does not exist.",
                "danger"
            )

            return redirect(
                url_for("main.admin_complaints")
            )

        # Saves the selected user's ID.
        complaint.target_user_id = target_user.id

    else:

        # Removes the target user when the complaint
        # is not shared with a specific person.
        complaint.target_user_id = None

    # Saves all complaint changes.
    db.session.commit()

    flash(
        "Complaint updated successfully!",
        "success"
    )

    # Returns to the admin complaints page.
    return redirect(
        url_for("main.admin_complaints")
    )
