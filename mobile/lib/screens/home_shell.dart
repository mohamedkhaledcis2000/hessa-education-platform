import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../l10n.dart';
import '../state/app_state.dart';
import 'attendance_screens.dart';
import 'fees_screen.dart';
import 'home_screens.dart';
import 'profile_screen.dart';
import 'schedule_screen.dart';
import 'tasks_screens.dart';

class _Tab {
  const _Tab(this.label, this.icon, this.page);
  final String label;
  final IconData icon;
  final Widget page;
}

/// Bottom navigation with the tabs each role needs.
class HomeShell extends StatefulWidget {
  const HomeShell({super.key});

  @override
  State<HomeShell> createState() => _HomeShellState();
}

class _HomeShellState extends State<HomeShell> {
  int _index = 0;

  List<_Tab> _tabs(String role) {
    switch (role) {
      case 'student':
        return const [
          _Tab('home', Icons.home_outlined, FamilyHome()),
          _Tab('tasks', Icons.assignment_outlined, TasksScreen()),
          _Tab('schedule', Icons.calendar_month_outlined, ScheduleScreen()),
          _Tab('profile', Icons.person_outline, ProfileScreen()),
        ];
      case 'parent':
        return const [
          _Tab('home', Icons.home_outlined, FamilyHome()),
          _Tab('tasks', Icons.assignment_outlined, TasksScreen()),
          _Tab('attendance', Icons.fact_check_outlined, ChildAttendanceScreen()),
          _Tab('fees', Icons.account_balance_wallet_outlined, FeesScreen()),
          _Tab('profile', Icons.person_outline, ProfileScreen()),
        ];
      case 'teacher':
        return const [
          _Tab('home', Icons.home_outlined, TeacherHome()),
          _Tab('tasks', Icons.assignment_outlined, TasksScreen()),
          _Tab('schedule', Icons.calendar_month_outlined, ScheduleScreen()),
          _Tab('profile', Icons.person_outline, ProfileScreen()),
        ];
      default: // owner / reception
        return const [
          _Tab('home', Icons.dashboard_outlined, StaffHome()),
          _Tab('schedule', Icons.calendar_month_outlined, ScheduleScreen()),
          _Tab('profile', Icons.person_outline, ProfileScreen()),
        ];
    }
  }

  @override
  Widget build(BuildContext context) {
    final role = context.watch<AppState>().role;
    final tabs = _tabs(role);
    final index = _index.clamp(0, tabs.length - 1);
    return Scaffold(
      body: SafeArea(child: IndexedStack(index: index, children: [for (final t in tabs) t.page])),
      bottomNavigationBar: NavigationBar(
        selectedIndex: index,
        onDestinationSelected: (i) => setState(() => _index = i),
        destinations: [
          for (final t in tabs) NavigationDestination(icon: Icon(t.icon), label: context.t(t.label)),
        ],
      ),
    );
  }
}
